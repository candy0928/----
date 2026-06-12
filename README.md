# TCP Client-Server Reverse String

A simple TCP client-server application implemented in Python.

## Environment

- Python Version: 3.9.6
- No external dependencies

## Description

The client reads text from a file, splits it into random-sized chunks, and sends them to the server.

The server receives each chunk, reverses the string, and sends the result back to the client.

The client collects all reversed chunks and writes the final output to `result.txt`.

## Files

```text
client.py
server.py
test.txt
```

## Run

Start server:

```bash

python server.py

```

Start client:

```bash

python client.py <IP> <PORT> <Lmin> <Lmax> <seed>

```

Example:

```bash

python client.py 127.0.0.1 8888 5 20 42

```

## Protocol

- Type 1: Initialization

- Type 2: Acknowledgement

- Type 3: Data Chunk

- Type 4: Reversed Data

## Output

Client:

- result.txt

- run_log.txt

Server:

- server_result_*.txt

- server_log.txt
