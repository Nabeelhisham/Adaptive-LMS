
import json, boto3, uuid
dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"}
def resp(s,b): return {"statusCode":s,"headers":CORS,"body":json.dumps(b)}
def handler(event, context):
    method = event.get("httpMethod","GET")
    if method == "OPTIONS": return resp(200,"ok")
    table = dynamodb.Table("lms-quizzes")
    if method == "POST":
        body = json.loads(event.get("body") or "{}")
        item = {"quizId":str(uuid.uuid4()),"courseId":body.get("courseId",""),"question":body.get("question",""),"options":body.get("options",[]),"correctAnswer":body.get("correctAnswer","A")}
        table.put_item(Item=item)
        return resp(200, item)
    cid = (event.get("queryStringParameters") or {}).get("courseId")
    if cid:
        result = table.scan(FilterExpression=boto3.dynamodb.conditions.Attr("courseId").eq(cid))
    else:
        result = table.scan()
    return resp(200, result.get("Items",[]))
