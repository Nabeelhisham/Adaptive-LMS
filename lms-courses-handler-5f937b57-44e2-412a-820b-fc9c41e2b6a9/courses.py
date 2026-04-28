
import json, boto3, uuid
dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"}
def resp(s,b): return {"statusCode":s,"headers":CORS,"body":json.dumps(b)}
def get_method(event):
    if "requestContext" in event and "http" in event["requestContext"]:
        return event["requestContext"]["http"]["method"]
    return event.get("httpMethod","GET")
def get_path(event):
    if "requestContext" in event and "http" in event["requestContext"]:
        return event["requestContext"]["http"]["path"]
    return event.get("path","/courses")
def handler(event, context):
    method = get_method(event)
    path = get_path(event)
    if method == "OPTIONS": return resp(200,"ok")
    table = dynamodb.Table("lms-courses")
    if "/courses/" in path and method == "DELETE":
        cid = path.split("/courses/")[1]
        table.delete_item(Key={"courseId": cid})
        return resp(200, {"deleted": cid})
    if method == "POST":
        body = json.loads(event.get("body") or "{}")
        item = {"courseId": str(uuid.uuid4()), "title": body.get("title","Untitled"), "instructor": body.get("instructor","Unknown")}
        table.put_item(Item=item)
        return resp(200, item)
    result = table.scan()
    return resp(200, result.get("Items",[]))
