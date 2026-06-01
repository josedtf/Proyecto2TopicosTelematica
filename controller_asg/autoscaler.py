import time
from controller_asg.launcher import create_instance, destroy_instance

# Convertimos las constantes en un diccionario de configuración dinámico
config = {
    "MIN_INSTANCES": 2,
    "MAX_INSTANCES": 5,
    "SCALE_UP_THRESHOLD": 75.0,
    "SCALE_DOWN_THRESHOLD": 25.0
}

def calculate_average_load(instances):
    if not instances:
        return 0
    total = sum(data["cpu_load"] for data in instances.values())
    return total / len(instances)

def autoscaling_loop(instances):
    while True:
        current_instances = len(instances)

        while current_instances < config["MIN_INSTANCES"]:
            print("[BOOTSTRAP] Creando instancia mínima")
            create_instance()
            time.sleep(3)
            current_instances = len(instances)

        avg_load = calculate_average_load(instances)
        current_instances = len(instances)

        print("\n===== AUTOSCALER =====")
        print(f"Instancias: {current_instances}")
        print(f"Carga promedio: {avg_load:.2f}%")
        print(f"Umbrales -> Min: {config['SCALE_DOWN_THRESHOLD']}% | Max: {config['SCALE_UP_THRESHOLD']}%")

        if avg_load > config["SCALE_UP_THRESHOLD"]:
            if current_instances < config["MAX_INSTANCES"]:
                print("[SCALE UP] Crear nueva instancia")
                create_instance()
            else:
                print("[MAX LIMIT] No se pueden crear más")

        elif avg_load < config["SCALE_DOWN_THRESHOLD"]:
            if current_instances > config["MIN_INSTANCES"]:
                print("[SCALE DOWN] Destruir instancia")
                destroy_instance()
            else:
                print("[MIN LIMIT] No se pueden destruir más")
        else:
            print("[NORMAL] No hacer nada")

        print("======================\n")
        time.sleep(10)