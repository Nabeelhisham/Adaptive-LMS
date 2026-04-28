import json
import boto3
import os
import uuid
from datetime import datetime

s3 = boto3.client("s3", region_name="ap-south-1")
BUCKET = os.environ.get("VIDEO_BUCKET", "adaptive-lms-videos-148274106404")

def lambda_handler(event, context):
    headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "Content-Type,Authorization",
        "Access-Control-Allow-Methods": "GET,OPTIONS"
    }
    if event.get("httpMethod") == "OPTIONS":
        return {"statusCode": 200, "headers": headers, "body": ""}
    try:
        params = event.get("queryStringParameters") or {}
        filename = params.get("filename", f"lecture-{uuid.uuid4().hex[:8]}.mp4")
        content_type = params.get("contentType", "video/mp4")
        # Sanitize filename
        safe_name = "".join(c for c in filename if c.isalnum() or c in ".-_ ").replace(" ", "-")
        timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
        key = f"uploads/{timestamp}-{safe_name}"
        # Generate pre-signed URL valid 15 minutes
        presigned_url = s3.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": BUCKET,
                "Key": key,
                "ContentType": content_type
            },
            ExpiresIn=900
        )
        return {
            "statusCode": 200,
            "headers": headers,
            "body": json.dumps({
                "uploadUrl": presigned_url,
                "key": key,
                "bucket": BUCKET,
                "expiresIn": 900
            })
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": headers,
            "body": json.dumps({"error": str(e)})
        }
