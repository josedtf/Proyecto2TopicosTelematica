import boto3
import requests
import socket

# === CONFIGURACIÓN DE AWS ===
# Reemplaza estos valores con los tuyos
AMI_ID = 'ami-0007f9fe434c9340c'  # Pega aquí el ID de la AMI que acabas de crear
KEY_NAME = 'keyP2'               # El nombre exacto de tu llave de AWS Academy
SG_ID = 'sg-0dae0761d0d103731'    # El ID de tu Security Group (lo ves en la consola de AWS)
REGION = 'us-east-1'              # Cambia esto si tu consola de AWS está en otra región

# Cliente de boto3 usando las credenciales configuradas en tu sistema
ec2 = boto3.client('ec2', region_name=REGION)

# Lista para llevar el control de los IDs reales de las instancias creadas
active_instances = []

def get_private_ip():
    """Obtiene la IP privada de esta máquina en la red de AWS"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "localhost"

def create_instance():
    print("[AWS SDK] Solicitando nueva instancia EC2...")
    
    # Obtenemos la IP donde está corriendo el MonitorS (tu máquina actual)
    monitor_s_ip = get_private_ip()
    
    # User Data: Script que se inyecta en la máquina apenas nace.
    # Guarda la IP central en el entorno y reinicia el servicio gRPC para que la lea.
    user_data_script = f"""#!/bin/bash
sed -i '/\\[Service\\]/a Environment="MONITOR_S_IP={monitor_s_ip}"' /etc/systemd/system/monitor_c.service
systemctl daemon-reload
systemctl restart monitor_c.service
"""
    
    try:
        response = ec2.run_instances(
            ImageId=AMI_ID,
            InstanceType='t2.micro',
            KeyName=KEY_NAME,
            SecurityGroupIds=[SG_ID],
            MinCount=1,
            MaxCount=1,
            UserData=user_data_script,
            TagSpecifications=[{
                'ResourceType': 'instance',
                'Tags': [{'Key': 'Name', 'Value': 'AppInstance-AutoScaled'}]
            }]
        )
        
        instance_id = response['Instances'][0]['InstanceId']
        active_instances.append(instance_id)
        print(f"[INSTANCE CREATED] ID de AWS: {instance_id}")
        
    except Exception as e:
        print(f"[AWS ERROR] No se pudo crear la instancia: {e}")

def destroy_instance():
    if active_instances:
        instance_id = active_instances.pop()
        print(f"[AWS SDK] Destruyendo instancia {instance_id}...")
        
        try:
            ec2.terminate_instances(InstanceIds=[instance_id])
            print("[INSTANCE DESTROYED]")
        except Exception as e:
            print(f"[AWS ERROR] No se pudo destruir la instancia: {e}")