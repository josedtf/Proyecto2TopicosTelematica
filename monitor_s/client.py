import grpc
import time
import sys
import os

sys.path.append(os.path.abspath("../generated"))

from generated import monitor_pb2
from generated import monitor_pb2_grpc


channel = grpc.insecure_channel('localhost:50051')

stub = monitor_pb2_grpc.MonitorServiceStub(channel)


while True:

    response = stub.Ping(
        monitor_pb2.Empty()
    )

    metrics = stub.GetMetrics(
        monitor_pb2.Empty()
    )

    print("Ping:", response.message)
    print("CPU Load:", metrics.cpu_load)

    print("----------------------")

    time.sleep(5)