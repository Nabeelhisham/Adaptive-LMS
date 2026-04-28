
import json, boto3, uuid
dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"}
def resp(s,b): return {"statusCode":s,"headers":CORS,"body":json.dumps(b)}
def handler(event, context):
    method = event.get("httpMethod","GET")
    if method == "OPTIONS": return resp(200,"ok")
    table = dynamodb.Table("lms-student-progress")
    if method == "POST":
        body = json.loads(event.get("body") or "{}")
        item = {"resultId":str(uuid.uuid4()),"studentId":body.get("studentId","anonymous"),"quizId":body.get("quizId",""),"score":str(body.get("score",0))}
        table.put_item(Item=item)
        return resp(200, item)
    result = table.scan()
    return resp(200, result.get("Items",[]))
