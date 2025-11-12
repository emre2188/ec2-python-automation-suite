import boto3
import json

def load_config(config_path='config.json'):
    with open(config_path) as f:
        return json.load(f)

def launch_instance():
    ec2 = boto3.client('ec2')
    config = load_config()

    try:
        response = ec2.run_instances(
            ImageId=config['ImageId'],
            InstanceType=config['InstanceType'],
            KeyName=config['KeyName'],
            SecurityGroupIds=config['SecurityGroupIds'],
            SubnetId=config['SubnetId'],
            TagSpecifications=config['TagSpecifications'],
            MinCount=config['MinCount'],
            MaxCount=config['MaxCount']
        )

        instance = response['Instances'][0]
        instance_id = instance['InstanceId']
        print(f"✅ Launched instance: {instance_id}")

    except Exception as e:
        print(f"❌ Failed to launch instance: {e}")

if __name__ == "__main__":
    launch_instance()