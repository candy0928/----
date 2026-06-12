import socket        
import struct          
from datetime import datetime  
from threading import Thread   
import sys
#conn = 客户端连接对象 connection socket 电话线路相当于java里面的ClientHandler
#目标端口 → 客户端发：Type1、Type3
#源端口  → 服务端发：Type2、Type4
OUTPUT_FILE_PREFIX = "server_result"
LOG_FILE = "server_log.txt"


def log(msg):
    line = f"{datetime.now()} - {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def recv_all(conn, n):
    """确保接收完整数据"""
    data = b''
    while len(data) < n:
        packet = conn.recv(n - len(data))
        if not packet:
            raise ConnectionError("Client disconnected")
        data += packet
    return data


def send_all(conn, data):
    """确保发送完整数据"""
    total = 0
    while total < len(data):
        sent = conn.send(data[total:])
        if sent == 0:
            raise ConnectionError("Socket broken")
        total += sent


def handle_client(conn, addr, client_id):
    """处理单个客户端"""
    log(f"[Client {client_id}] Connected: {addr}")

    try:
        # 1️⃣ 接收 Type=1 + 总块数 N
        header = recv_all(conn, 6)
        t, n = struct.unpack("!HI", header)# 解包成 类型t、总块数n
        if t != 1:
            log(f"[Client {client_id}] Protocol error: expected Type=1")
            conn.close()
            return

        log(f"[Client {client_id}] Expecting {n} chunks")

        # 回复 Type=2
        send_all(conn, struct.pack("!H", 2))
        log(f"[Client {client_id}] Sent Type=2 ACK")

        results = []

        # 循环接收 Type=3
        for i in range(n):
            header = recv_all(conn, 6)
            t, length = struct.unpack("!HI", header)
            if t != 3:
                log(f"[Client {client_id}] Protocol error: expected Type=3 got {t}")
                break

            data = recv_all(conn, length)
            text = data.decode("utf-8")

            # 反转字符串
            reversed_text = text[::-1]
            results.append(reversed_text)

            # 打印 reversed 文本
            log(f"[Client {client_id}] [REVERSED {i+1}/{n}] {reversed_text}")

            # 返回 Type=4
            resp = struct.pack("!HI", 4, len(reversed_text.encode("utf-8"))) + reversed_text.encode("utf-8")
            send_all(conn, resp)

        # 4️⃣ 输出最终文件（每个客户端单独文件）
        final_text = "".join(results)
        output_file = f"{OUTPUT_FILE_PREFIX}_{client_id}.txt"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(final_text)

        log(f"[Client {client_id}] Final result written to {output_file}")

    except Exception as e:
        log(f"[Client {client_id}] Error: {e}")

    finally:
        conn.close()
        log(f"[Client {client_id}] Connection closed")


def main():
    if len(sys.argv) != 2:
        print("Usage: python server.py <Port>")
        return

    host = "0.0.0.0"
    port = int(sys.argv[1])

    # 初始化日志文件
    open(LOG_FILE, "w", encoding="utf-8").close()

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((host, port))
    server.listen(5)

    log(f"Server started on {host}:{port}")

    client_counter = 0

    while True:
        conn, addr = server.accept()
        client_counter += 1
        t = Thread(target=handle_client, args=(conn, addr, client_counter))
        t.daemon = True  # 线程随主程序退出而退出
        t.start()


if __name__ == "__main__":
    main()
