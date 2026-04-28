import json
import boto3
import os

def lambda_handler(event, context):
    s3 = boto3.client('s3', region_name='ap-south-1')
    bucket = os.environ.get('VIDEOS_BUCKET', 'adaptive-lms-videos-148274106404')
    try:
        response = s3.list_objects_v2(Bucket=bucket)
        videos = []
        for obj in response.get('Contents', []):
            key = obj['Key']
            if not any(key.endswith(ext) for ext in ['.mp4','.mov','.avi','.mkv','.webm']):
                continue
            url = s3.generate_presigned_url('get_object', Params={'Bucket':bucket,'Key':key}, ExpiresIn=3600)
            name = key.split('/')[-1]
            for ext in ['.mp4','.mov','.avi','.mkv','.webm']:
                name = name.replace(ext,'')
            name = name.replace('_',' ').title()
            videos.append({'key':key,'name':name,'url':url,'size':str(round(obj['Size']/1024/1024,1))+' MB','lastModified':str(obj['LastModified'])})
        return {'statusCode':200,'headers':{'Access-Control-Allow-Origin':'*','Content-Type':'application/json'},'body':json.dumps(videos)}
    except Exception as e:
        return {'statusCode':500,'headers':{'Access-Control-Allow-Origin':'*'},'body':json.dumps([])}
