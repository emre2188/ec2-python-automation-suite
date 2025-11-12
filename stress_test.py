import boto3
import paramiko
import time

# ======== CONFIGURATION ========
REGION = 'us-east-1'
SSH_KEY_PATH = '/Users/emreogultekin/PyProject/emre-python-proj.pem'  # <-- Update this
SSH_USER = 'ec2-user'  # or 'ubuntu', etc.
CPU_WORKERS = 2
STRESS_DURATION = 60
# ===============================

def get_instances_with_public_ip(region):
    ec2 = boto3.client('ec2', region_name=region)
    instances_info = []

    response = ec2.describe_instances(
        Filters=[{'Name': 'instance-state-name', 'Values': ['running']}]
    )

    for reservation in response['Reservations']:
        for instance in reservation['Instances']:
            public_ip = instance.get('PublicIpAddress')
            if public_ip:
                instances_info.append({
                    'InstanceId': instance['InstanceId'],
                    'PublicIp': public_ip
                })
    return instances_info

def run_stress_test(ip, ssh_user, ssh_key_path):
    print(f"Connecting to {ip}...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        ssh.connect(ip, username=ssh_user, key_filename=ssh_key_path, timeout=10)

        # Install stress if not present
        stdin, stdout, stderr = ssh.exec_command("which stress || sudo yum install -y stress || sudo apt-get install -y stress")
        stdout.channel.recv_exit_status()

        # Run the stress test
        print(f"Running stress test on {ip}...")
        ssh.exec_command(f"stress --cpu {CPU_WORKERS} --timeout {STRESS_DURATION} &")
        print(f"Stress test started on {ip}.")
    except Exception as e:
        print(f"Error with {ip}: {e}")
    finally:
        ssh.close()

def main():
    instances = get_instances_with_public_ip(REGION)
    if not instances:
        print("No running instances with public IPs found.")
        return

    for instance in instances:
        print(f"Instance: {instance['InstanceId']} | IP: {instance['PublicIp']}")
        run_stress_test(instance['PublicIp'], SSH_USER, SSH_KEY_PATH)
        time.sleep(2)  # Optional: short delay between connections

if __name__ == "__main__":
    main()
