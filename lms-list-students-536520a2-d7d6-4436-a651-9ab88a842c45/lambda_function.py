import json,boto3
dynamodb=boto3.resource("dynamodb",region_name="ap-south-1")
def lambda_handler(event,context):
    try:
        t=dynamodb.Table("lms-students");r=t.scan();s=r.get("Items",[])
        while "LastEvaluatedKey" in r:
            r=t.scan(ExclusiveStartKey=r["LastEvaluatedKey"]);s.extend(r.get("Items",[]))
        return {"statusCode":200,"headers":{"Content-Type":"application/json","Access-Control-Allow-Origin":"*"},"body":json.dumps({"students":s,"count":len(s)},default=str)}
    except Exception as e:
        return {"statusCode":500,"headers":{"Content-Type":"application/json","Access-Control-Allow-Origin":"*"},"body":json.dumps({"error":str(e)})}
