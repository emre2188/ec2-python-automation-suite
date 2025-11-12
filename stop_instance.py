import boto3

def get_instances_by_tag(key, value):
    ec2 = boto3.client('ec2')
    response = ec2.describe_instances(
        Filters=[
            {'Name': f'tag:{key}', 'Values': [value]},
            {'Name': 'instance-state-name', 'Values': ['running']}
        ]
    )
    instances = []
    for reservation in response['Reservations']:
        for instance in reservation['Instances']:
            instances.append(instance['InstanceId'])
    return instances

def stop_instances(instance_ids):
    if not instance_ids:
        print("No instances to stop.")
        return

    ec2 = boto3.client('ec2')
    try:
        response = ec2.stop_instances(InstanceIds=instance_ids)
        stopping = response.get('StoppingInstances', [])
        for instance in stopping:
            print(f"Stopping instance {instance['InstanceId']}: {instance['PreviousState']['Name']} -> {instance['CurrentState']['Name']}")
    except Exception as e:
        print(f"Failed to stop instances: {e}")

if __name__ == "__main__":
    tag_key = 'Environment'   # Replace with your tag key
    tag_value = 'dev'         # Replace with your tag value

    print(f"Looking for running instances with tag {tag_key}={tag_value}...")
    instances_to_stop = get_instances_by_tag(tag_key, tag_value)

    if instances_to_stop:
        print(f"Found instances: {instances_to_stop}")
        stop_instances(instances_to_stop)
    else:
        print("No running instances found with that tag.")
