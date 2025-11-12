import boto3
import datetime

# ------------------------
# Configuration
# ------------------------
TAG_KEY = 'Environment'
TAG_VALUE = 'dev'
CPU_THRESHOLD = 10  # Percent for average CPU underutilization
SPIKE_THRESHOLD = 80  # Percent for spike detection
INSTANCE_TYPE_MAP = {
    't3.large': 't3.medium',
    't3.medium': 't3.small',
    't3.small': 't3.micro'
}

# ------------------------
# Helper Functions
# ------------------------

def get_all_regions():
    ec2 = boto3.client('ec2')
    regions = ec2.describe_regions()['Regions']
    return [region['RegionName'] for region in regions]

def has_tag(tags, key, value):
    if not tags:
        return False
    for tag in tags:
        if tag['Key'] == key and tag['Value'] == value:
            return True
    return False

def get_instances(tag_key=None, tag_value=None):
    all_instances = []
    regions = get_all_regions()

    for region in regions:
        ec2 = boto3.client('ec2', region_name=region)
        try:
            response = ec2.describe_instances()
            for res in response['Reservations']:
                for inst in res['Instances']:
                    if inst['State']['Name'] == 'running':
                        if tag_key and tag_value:
                            if not has_tag(inst.get('Tags'), tag_key, tag_value):
                                continue
                        all_instances.append({
                            'InstanceId': inst['InstanceId'],
                            'InstanceType': inst['InstanceType'],
                            'Region': region,
                            'Tags': inst.get('Tags', [])
                        })
        except Exception as e:
            print(f"❌ Error in region {region}: {e}")
    return all_instances

def get_cpu_utilization(instance_id, region):
    cloudwatch = boto3.client('cloudwatch', region_name=region)
    end = datetime.datetime.utcnow()
    start = end - datetime.timedelta(days=7)

    try:
        metrics = cloudwatch.get_metric_statistics(
            Namespace='AWS/EC2',
            MetricName='CPUUtilization',
            Dimensions=[{'Name': 'InstanceId', 'Value': instance_id}],
            StartTime=start,
            EndTime=end,
            Period=3600 * 6,  # every 6 hours
            Statistics=['Average']
        )

        datapoints = metrics['Datapoints']
        if not datapoints:
            return None
        avg_cpu = sum([d['Average'] for d in datapoints]) / len(datapoints)
        return round(avg_cpu, 2)
    except Exception as e:
        print(f"⚠️ Error getting CPU metrics for {instance_id}: {e}")
        return None

def get_cpu_spikes(instance_id, region, days=7, spike_threshold=SPIKE_THRESHOLD):
    cloudwatch = boto3.client('cloudwatch', region_name=region)
    end = datetime.datetime.utcnow()
    start = end - datetime.timedelta(days=days)

    try:
        metrics = cloudwatch.get_metric_statistics(
            Namespace='AWS/EC2',
            MetricName='CPUUtilization',
            Dimensions=[{'Name': 'InstanceId', 'Value': instance_id}],
            StartTime=start,
            EndTime=end,
            Period=300,  # 5-minute intervals
            Statistics=['Maximum']
        )
        datapoints = metrics['Datapoints']
        if not datapoints:
            return False, None
        
        spikes = [d['Maximum'] for d in datapoints if d['Maximum'] >= spike_threshold]
        has_spike = len(spikes) > 0
        max_spike = max(spikes) if has_spike else None
        
        return has_spike, max_spike

    except Exception as e:
        print(f"⚠️ Error getting CPU spikes for {instance_id}: {e}")
        return False, None

def recommend_instance_type(current_type):
    return INSTANCE_TYPE_MAP.get(current_type, None)

# ------------------------
# Main Analyzer
# ------------------------

def analyze_instances():
    instances = get_instances(tag_key=TAG_KEY, tag_value=TAG_VALUE)

    if not instances:
        print("No matching instances found.")
        return

    for inst in instances:
        instance_id = inst['InstanceId']
        region = inst['Region']
        instance_type = inst['InstanceType']

        avg_cpu = get_cpu_utilization(instance_id, region)
        if avg_cpu is None:
            print(f"{instance_id} ({region}) - No CPU data available.")
            continue

        print(f"{instance_id} [{instance_type}] @ {region} - Avg CPU: {avg_cpu}%")

        if avg_cpu < CPU_THRESHOLD:
            recommendation = recommend_instance_type(instance_type)
            if recommendation:
                print(f"  🔁 Underutilized. Recommend switching to: {recommendation}")
            else:
                print(f"  ⚠️ Underutilized, but no smaller type mapped.")
        else:
            print("  ✅ Utilization is normal.")

        # Spike detection
        has_spike, max_spike = get_cpu_spikes(instance_id, region)
        if has_spike:
            print(f"  ⚠️ CPU Spike detected! Max CPU usage was {max_spike:.2f}% in the last 7 days.")
        else:
            print("  ✅ No significant CPU spikes detected.")

# ------------------------
# Run
# ------------------------

if __name__ == "__main__":
    analyze_instances()
