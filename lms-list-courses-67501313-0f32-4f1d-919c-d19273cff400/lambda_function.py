import json, boto3, os
from decimal import Decimal

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal): return float(obj)
        return super().default(obj)

def lambda_handler(event, context):
    ddb = boto3.resource('dynamodb', region_name='ap-south-1')
    headers = {'Access-Control-Allow-Origin':'*','Content-Type':'application/json'}
    try:
        table = ddb.Table('lms-courses')
        result = table.scan()
        items = result.get('Items', [])
        courses = []
        for item in items:
            if item.get('module_id') == 'META' or 'title' in item:
                courses.append({
                    'courseId': item.get('course_id', item.get('courseId','')),
                    'title': item.get('title',''),
                    'instructor': item.get('instructor',''),
                    'duration': item.get('duration',''),
                    'modules': int(item.get('modules', 0)),
                    'level': item.get('level',''),
                    'rating': float(item.get('rating', 0)),
                    'enrolled': int(item.get('enrolled', 0)),
                    'description': item.get('description',''),
                    'tags': list(item.get('tags',[])),
                    'videoCount': int(item.get('videoCount', 0)),
                    'status': item.get('status','active'),
                })
        return {'statusCode':200,'headers':headers,'body':json.dumps(courses,cls=DecimalEncoder)}
    except Exception as e:
        return {'statusCode':500,'headers':headers,'body':json.dumps([])}
