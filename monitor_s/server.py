import grpc
from concurrent import futures
import time
import threading
import sys
import os
from monitor_s.web_server import run_web_server

sys.path.append(os.path.abspath("../generated"))

from generated import monitor_pb2
from generated import monitor_pb2_grpc

from controller_asg.autoscaler import autoscaling_loop


registered_instances = {}


class MonitorCentral(monitor_pb2_grpc.MonitorServiceServicer):

    def Register(self, request, context):

        registered_instances[request.instance_id] = {
            "ip": request.ip,
            "port": request.port,
            "last_seen": time.time(),
            "cpu_load": 0
        }

        print(f"[REGISTER] {request.instance_id} -> {request.ip}")

        return monitor_pb2.Status(success=True)

    def Deregister(self, request, context):

        if request.instance_id in registered_instances:
            del registered_instances[request.instance_id]

        print(f"[DEREGISTER] {request.instance_id}")

        return monitor_pb2.Status(success=True)


def monitor_instances():

    while True:

        print("\n===== INSTANCIAS ACTIVAS =====")

        for instance_id, data in registered_instances.items():

            print(f"{instance_id} -> {data['ip']}")

        print("==============================\n")

        time.sleep(10)

def check_instances():

    while True:

        for instance_id, data in list(registered_instances.items()):

            try:

                address = f"{data['ip']}:{data['port']}"

                channel = grpc.insecure_channel(address)

                stub = monitor_pb2_grpc.MonitorServiceStub(channel)

                stub.Ping(
                    monitor_pb2.Empty()
                )

                metrics = stub.GetMetrics(
                    monitor_pb2.Empty()
                )

                data["cpu_load"] = metrics.cpu_load

                data["last_seen"] = time.time()

                print(f"[{instance_id}] CPU: {metrics.cpu_load:.2f}%")

            except Exception as e:

                print(f"[ERROR] {instance_id} desconectada")

                del registered_instances[instance_id]

        time.sleep(5)

def serve():

    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10)
    )

    monitor_pb2_grpc.add_MonitorServiceServicer_to_server(
        MonitorCentral(),
        server
    )

    server.add_insecure_port('[::]:50052')

    server.start()

    print("MonitorS corriendo en puerto 50052")

    # Iniciar el servidor web (Dashboard)
    threading.Thread(
        target=run_web_server,
        args=(registered_instances,),
        daemon=True
    ).start()
    print("Dashboard Web corriendo en http://localhost:8080")
    
    threading.Thread(
        target=monitor_instances,
        daemon=True
    ).start()
    
    threading.Thread(
        target=check_instances,
        daemon=True
    ).start()
    
    threading.Thread(
        target=autoscaling_loop,
        args=(registered_instances,),
        daemon=True
    ).start()

    try:

        server.wait_for_termination()

    except KeyboardInterrupt:

        print("\n[MonitorS CLOSED]")

        server.stop(0)


if __name__ == "__main__":
    serve()