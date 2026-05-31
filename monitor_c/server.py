import grpc
from concurrent import futures
import time
import random
import uuid
import socket
import threading
import sys
import os

sys.path.append(os.path.abspath("../generated"))

from generated import monitor_pb2
from generated import monitor_pb2_grpc

import random

PORT = random.randint(50051, 60000)


current_load = 10

INSTANCE_ID = str(uuid.uuid4())[:8]


def get_local_ip():

    return socket.gethostbyname(socket.gethostname())


class MonitorService(monitor_pb2_grpc.MonitorServiceServicer):

    def Ping(self, request, context):

        return monitor_pb2.Pong(
            message="PONG"
        )

    def GetMetrics(self, request, context):

        global current_load

        current_load += random.uniform(-5, 5)

        current_load = max(0, min(100, current_load))

        return monitor_pb2.Metrics(
            cpu_load=current_load
        )


def register_to_monitor_s():
    # Lee la IP del servidor desde el sistema operativo
    monitor_s_ip = os.environ.get("MONITOR_S_IP", "localhost")
    target_address = f"{monitor_s_ip}:50052"
    
    while True:
        try:
            channel = grpc.insecure_channel(target_address)
            stub = monitor_pb2_grpc.MonitorServiceStub(channel)
            response = stub.Register(
                monitor_pb2.RegisterRequest(
                    instance_id=INSTANCE_ID,
                    ip=get_local_ip(),
                    port=PORT
                )
            )
            print(f"[REGISTERED TO MonitorS at {target_address}]")
            break
        except Exception as e:
            print("No se pudo registrar:", e)
            time.sleep(5)


def serve():

    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10)
    )

    monitor_pb2_grpc.add_MonitorServiceServicer_to_server(
        MonitorService(),
        server
    )

    server.add_insecure_port(f'[::]:{PORT}')

    server.start()

    print(f"MonitorC iniciado [{INSTANCE_ID}]")

    threading.Thread(
        target=register_to_monitor_s,
        daemon=True
    ).start()

    try:

        server.wait_for_termination()

    except KeyboardInterrupt:

        print(f"\n[MonitorC CLOSED] [{INSTANCE_ID}]")

        server.stop(0)


if __name__ == "__main__":
    serve()