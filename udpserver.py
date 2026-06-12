import socket
import random
import time
import sys  
from udpprotocol import *

def main():
    if len(sys.argv) != 2:
        print("Usage: python server.py <Port>")
        return

    SERVER_IP = "0.0.0.0"
    SERVER_PORT = int(sys.argv[1])  
    LOSS_RATE = 0.1

    # 创建 UDP 套接字
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    # 占用端口
    sock.bind((SERVER_IP, SERVER_PORT))
    print(f"Server listening on {SERVER_PORT}")

    # 我期望收到的下一个包序号（GBN 核心）
    expected_seq = 0
    # 是否已连接
    connected = False
    XOR_KEY = 0x5A3C

    while not connected:
        data, addr = sock.recvfrom(1024)  # data：收到的数据包（8 字节头部 + 数据）addr：客户端的 IP + 端口 1024：最大接收长度（足够大就行
        pkt_type, id, seq, ack, payload = parse_packet(data)
        # 判断：是不是客户端发来的「连接请求」？

        if pkt_type == TYPE_SYN:
            real_id = id ^ XOR_KEY
            if not (0 <= real_id <= 9999):
                print(f"[错误] ID 不合法：{real_id}，拒绝连接！")
                continue  
            print(f"[验证] ID 合法：{real_id}")
            print("recv SYN")
            # 服务端回复
            syn_ack = make_packet(
                TYPE_SYN_ACK,
                id,
                0,
                seq + 1
            )
            sock.sendto(syn_ack, addr)
            print("send SYN_ACK")
        # 判断：客户端发来最后的确认 ACK？ 是不是第三次握手
        elif pkt_type == TYPE_ACK:
            print("recv ACK")
            connected = True

    print("Connection Established")
    """
    如果是关闭请求 → 关闭连接
    如果是数据包 → 20% 概率丢包
    不丢包就回复 ACK（累计确认）
    """
    while True:
        data, addr = sock.recvfrom(1024)
        pkt_type, id, seq, ack, payload = parse_packet(data)
        if pkt_type == TYPE_FIN:
            fin_ack = make_packet(
                TYPE_FIN_ACK,
                id,
                0,
                0
            )
            sock.sendto(fin_ack, addr)
            print("Connection Closed")
            break
        # 如果收到的包 不是 数据包，我就直接跳过，不处理
        if pkt_type != TYPE_DATA:
            continue
        
        if random.random() < LOSS_RATE:
            print(f"[DROP] packet {seq}")
            continue

        print(f"[RECV] packet {seq}")

        if seq == expected_seq:
            expected_seq += 1
        # 打包 ACK 确认包 收到了【expected_seq】之前的所有包
        server_time = time.strftime("%H:%M:%S")
        ack_pkt = make_packet(
            TYPE_ACK,
            id,
            0,
            expected_seq,
            payload=server_time.encode()
        )
        sock.sendto(ack_pkt, addr)
        print(f"[SEND ACK] {expected_seq}")


if __name__ == "__main__":
    main()