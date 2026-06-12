import socket
import time
import pandas as pd
import sys

from udpprotocol import *
if len(sys.argv) != 3:
    print("Usage: python client.py <ServerIP> <ServerPort>")
    print("Example: python client.py 192.168.1.100 9999")
    exit()

SERVER_IP = sys.argv[1]
SERVER_PORT = int(sys.argv[2])


ID = 1316
XOR_KEY = 0x5A3C
send_id = ID ^ XOR_KEY  
WINDOW_SIZE = 5
PACKET_NUM = 30
total_sent = 0  

TIMEOUT = 2 
WINDOW_SIZE = 5  # 一次发5个包
PAYLOAD = b"X" * 80  # 每个包固定80字节

with open("test.txt", "r", encoding="utf-8") as f:
    text_data = f.read()
PAYLOAD = text_data.encode("utf-8").ljust(80, b" ")[:80]

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.settimeout(TIMEOUT)


server_addr = (SERVER_IP, SERVER_PORT)

#（客户端）发送：请求连接
syn = make_packet(
    TYPE_SYN,
    send_id,
    0,
    0
)
sock.sendto(syn, server_addr)
print("send SYN")

data, _ = sock.recvfrom(1024)
pkt_type, id, seq, ack, payload = parse_packet(data)
print("recv SYN_ACK")

ack_pkt = make_packet(
    TYPE_ACK,
    ID,
    0,
    ack
)

sock.sendto(ack_pkt, server_addr)
print("send ACK")
print("Connection Established")

# GBN
base = 0# # 窗口起点（已发送但未确认的第一个包）
next_seq = 0# 下一个要发送的包
send_time = {}# 记录每个包的发送时间（算 RTT）
rtts = []# 保存所有 RTT 值

while base < PACKET_NUM:

    while next_seq < base + WINDOW_SIZE and next_seq < PACKET_NUM:

        payload =PAYLOAD

        pkt = make_packet(
            TYPE_DATA,
            ID,
            next_seq,
            0,
            payload
        )

        sock.sendto(pkt, server_addr)
        total_sent += 1  
        send_time[next_seq] = time.time()
        start_byte = next_seq * 80
        end_byte = start_byte + 79
        print(f"[SEND] 第 {next_seq} 个（第 {start_byte}~{end_byte} 字节）client 端已经发送")
        next_seq += 1

    try:

        data, _ = sock.recvfrom(1024)
        pkt_type, id, seq, ack, payload = parse_packet(data)
        #收到确认号
        if pkt_type == TYPE_ACK:
            server_time = payload.decode().strip()
            #服务端每收到一个按序包，就返回累计确认 ACK，并在 ACK 中携带服务端系统时间；
            #时间是是服务端生成 ACK 报文那一刻的系统时间
            #RTT是客户端收到 ACK 的时间 - 客户端当初发送这个包的时间
            print(f"服务器当前时间：{server_time}")
            print(f"[ACK] {ack}")
            #累计确认
            for s in range(base, ack):
                if s in send_time:
                    #send_time[s]是“第 s 号数据包 被发送出去的那个时间
                    rtt = (time.time() - send_time[s]) * 1000
                    rtts.append(rtt)
                    start_byte = s * 80
                    end_byte = start_byte + 79
                    print(f"第 {s} 个（第 {start_byte}~{end_byte} 字节）server 端已经收到，RTT 是 {rtt:.2f} ms")
            base = ack#窗口向前滑动！

    except socket.timeout:
        print(f"[TIMEOUT] resend {base} ~ {next_seq-1}")
        #重传整个窗口
        #从 base 开始，把窗口里所有未确认包全部重发一遍
        for s in range(base, next_seq):
            payload =PAYLOAD

            pkt = make_packet(
                TYPE_DATA,
                ID,
                s,
                0,
                payload
            )

            sock.sendto(pkt, server_addr)
            total_sent += 1  
            send_time[s] = time.time()
            start_byte = s * 80
            end_byte = start_byte + 79
            print(f"[RESEND] 重传第 {s} 个（第 {start_byte}~{end_byte} 字节）数据包")


# close
fin = make_packet(
    TYPE_FIN,
    ID,
    0,
    0
)
sock.sendto(fin, server_addr)

try:
    data, _ = sock.recvfrom(1024)
    pkt_type, id, seq, ack, payload = parse_packet(data)
    if pkt_type == TYPE_FIN_ACK:
        print("Connection Closed")

except:
    pass

# RTT 
print("\n===== RESULT =====")

print("\n【汇总统计】")
print(f"计划发送包数：{PACKET_NUM}")
print(f"实际发送包数：{total_sent}")
try:
    if len(rtts) > 0:
        import pandas as pd
        s = pd.Series(rtts)

        print(f"最小 RTT：{s.min():.2f} 毫秒")
        print(f"最大 RTT：{s.max():.2f} 毫秒")
        print(f"平均 RTT：{s.mean():.2f} 毫秒")
        print(f"RTT 标准差：{s.std():.2f} 毫秒")

        # 丢包率
        loss_rate = (1 - PACKET_NUM / total_sent) * 100
        print(f"丢包率：{loss_rate:.2f} %")
    else:
        print("无有效 RTT 数据")

except Exception as e:
    print(f"统计时出现异常：{e}")
    print("无法完成 RTT 统计")

sock.close()