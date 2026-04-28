import json, boto3
from decimal import Decimal

class DecimalEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, Decimal): return float(o)
        return super().default(o)

def lambda_handler(event, context):
    headers = {'Content-Type':'application/json','Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'*','Access-Control-Allow-Methods':'*'}
    if (event.get('requestContext',{}).get('http',{}).get('method','') == 'OPTIONS'):
        return {'statusCode':200,'headers':headers,'body':''}
    try:
        db = boto3.resource('dynamodb', region_name='ap-south-1')
        table = db.Table('lms-courses')
        result = table.scan(Limit=6)
        courses = result.get('Items', [])
        return {'statusCode':200,'headers':headers,'body':json.dumps({'recommendations':courses},cls=DecimalEncoder)}
    except Exception as e:
        return {'statusCode':500,'headers':headers,'body':json.dumps({'error':str(e)})}
