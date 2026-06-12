import struct
#头格式是类型(2B) + 学号(2B) + 序号seq(2B) + 确认号ack(2B)
HEADER_FORMAT = "!HHHH"
#自动算出头长度 = 8 字节。
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
TYPE_SYN = 1#建立连接请求
TYPE_SYN_ACK = 2#同意连接
TYPE_ACK = 3#确认收到
TYPE_DATA = 4#数据报文
TYPE_FIN = 5#关闭连接
TYPE_FIN_ACK = 6#同意关闭

#打包函数
def make_packet(pkt_type, id, seq, ack, payload=b''):
    header = struct.pack(
        HEADER_FORMAT,
        pkt_type,
        id,
        seq,
        ack
    )
    return header + payload

#解包函数
def parse_packet(data):
    pkt_type, id, seq, ack = struct.unpack(
        HEADER_FORMAT,
        data[:HEADER_SIZE]
    )

    payload = data[HEADER_SIZE:]

    return pkt_type, id, seq, ack, payload
