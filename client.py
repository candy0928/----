import socket
import struct
import random
import sys
from datetime import datetime
#客户端只收2和4

def log(message):
    with open("run_log.txt", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now()} - {message}\n")

def read_file(filename):
    with open(filename, "r", encoding="utf-8") as f:
        return f.read()

def split_content(content, Lmin, Lmax, seed):
    random.seed(seed)
    chunks = []
    i = 0
    while i < len(content):
        length = random.randint(Lmin, Lmax)
        chunk = content[i:i+length]
        chunks.append(chunk)
        i += length
    return chunks

def send_all(sock, data):
    total_sent = 0
    while total_sent < len(data):
        sent = sock.send(data[total_sent:])
        if sent == 0:
            raise RuntimeError("socket connection broken")
        total_sent += sent

def recv_all(sock, n):
    data = b''
    while len(data) < n:
        packet = sock.recv(n - len(data))
        if not packet:
            raise RuntimeError("socket connection broken")
        data += packet
    return data

def main():
    if len(sys.argv) != 6:
        print("Usage: python client.py <IP> <Port> <Lmin> <Lmax> <seed>")
        return

    server_ip = sys.argv[1]
    server_port = int(sys.argv[2])
    Lmin = int(sys.argv[3])
    Lmax = int(sys.argv[4])
    seed = int(sys.argv[5])

    content = read_file("test.txt")
    chunks = split_content(content, Lmin, Lmax, seed)
    total_blocks = len(chunks)

    log(f"Total blocks to send: {total_blocks}")
    #s = 客户端的连接套接字（相当于客户端这边的 “管道”）
    #和服务端的 conn 是同一个东西，只是名字不同
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((server_ip, server_port))
        log(f"Connected to {server_ip}:{server_port}")

        # 初始化 Type=1
        packet = struct.pack('!HI', 1, total_blocks)
        send_all(s, packet)
        log(f"Sent Type=1, total blocks={total_blocks}")

        # 等待服务器确认 Type=2
        data = recv_all(s, 2)
        type_recv, = struct.unpack('!H', data)
        if type_recv != 2:
            log(f"Expected Type=2, got {type_recv}")
            return
        log("Server confirmed, Type=2 received")

        # 3️⃣ 发送数据块并接收反转结果
        result_chunks = []
        for idx, chunk in enumerate(chunks):
            chunk_bytes = chunk.encode("utf-8")
            packet = struct.pack('!HI', 3, len(chunk_bytes)) + chunk_bytes
            send_all(s, packet)
            log(f"Sent block {idx+1}/{total_blocks}, length={len(chunk_bytes)}")

            # 接收服务器返回 Type=4
            header = recv_all(s, 6)
            t, length = struct.unpack('!HI', header)
            if t != 4:
                log(f"Expected Type=4, got {t}")
                return

            data = recv_all(s, length)
            reversed_text = data.decode("utf-8") # 转成字符串
            result_chunks.append(reversed_text)

            # 在客户端终端打印每块反转文本
            print(f"第{idx+1}块：{reversed_text}")

            log(f"Received block {idx+1}/{total_blocks}, length={length}")

    # 拼接并写入 result.txt
    result = ''.join(result_chunks)
    with open("result.txt", "w", encoding="utf-8") as f:
        f.write(result)
    log("Result written to result.txt")

if __name__ == "__main__":
    main()
