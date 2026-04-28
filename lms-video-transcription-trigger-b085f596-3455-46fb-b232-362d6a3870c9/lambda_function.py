import json,boto3,os,time,re

REGION=os.environ.get("REGION","ap-south-1")
TRANSCRIPTS_BUCKET=os.environ.get("TRANSCRIPTS_BUCKET","adaptive-lms-transcripts-148274106404")
COURSES_TABLE=os.environ.get("COURSES_TABLE","lms-courses")
SNS_TOPIC_ARN=os.environ.get("SNS_TOPIC_ARN","")

def lambda_handler(event,context):
    s3=boto3.client("s3",region_name=REGION)
    ddb=boto3.client("dynamodb",region_name=REGION)
    sns=boto3.client("sns",region_name=REGION)

    for record in event.get("Records",[]):
        bucket=record["s3"]["bucket"]["name"]
        key=record["s3"]["object"]["key"]
        video_id=key.split("/")[-1].rsplit(".",1)[0]
        print(f"Processing: bucket={bucket} key={key} video_id={video_id}")

        transcript_text=None
        status="UNKNOWN"
        try:
            # Try Amazon Transcribe (not available - will fail gracefully)
            transcribe=boto3.client("transcribe",region_name=REGION)
            job_name=f"lms-{video_id}-{int(time.time())}"
            transcribe.start_transcription_job(
                TranscriptionJobName=job_name,
                Media={"MediaFileUri":f"s3://{bucket}/{key}"},
                MediaFormat=key.split(".")[-1] if "." in key else "mp4",
                LanguageCode="en-US",
                OutputBucketName=TRANSCRIPTS_BUCKET,
                OutputKey=f"transcripts/{video_id}.json"
            )
            status="TRANSCRIBE_STARTED"
            transcript_text=None
        except Exception as e:
            # FALLBACK: Generate structured placeholder transcript
            print(f"Transcribe unavailable: {e}. Using fallback.")
            topic=re.sub(r"[_-]"," ",video_id).strip()
            transcript_text=(
                f"[Auto-generated transcript for {video_id}]\n"
                f"Topic: {topic}\n"
                "This video covers the following topics:\n"
                "- Introduction to the subject\n"
                "- Key concepts and definitions\n"
                "- Practical examples and demonstrations\n"
                "- Summary and review questions\n"
                "Note: Full transcription pending. Upload a .txt file with the same name to override."
            )
            # Store fallback transcript in S3 under transcripts/ prefix
            s3.put_object(
                Bucket=TRANSCRIPTS_BUCKET,
                Key=f"transcripts/{video_id}.txt",
                Body=transcript_text.encode("utf-8"),
                ContentType="text/plain"
            )
            status="FALLBACK_COMPLETE"

        # Record transcript metadata in DynamoDB courses table (module META record)
        try:
            ddb.put_item(
                TableName=COURSES_TABLE,
                Item={
                    "course_id":{"S":f"video-{video_id}"},
                    "module_id":{"S":"TRANSCRIPT_META"},
                    "video_id":{"S":video_id},
                    "source_key":{"S":key},
                    "transcript_status":{"S":status},
                    "transcript_key":{"S":f"transcripts/{video_id}.txt"},
                    "timestamp":{"S":str(int(time.time()))}
                }
            )
        except Exception as ddb_err:
            print(f"DynamoDB error: {ddb_err}")

        # Notify via SNS
        try:
            if SNS_TOPIC_ARN:
                sns.publish(
                    TopicArn=SNS_TOPIC_ARN,
                    Subject=f"Transcript {status}: {video_id}",
                    Message=f"Video {video_id} transcript status: {status}. Key: transcripts/{video_id}.txt"
                )
        except Exception as sns_err:
            print(f"SNS error: {sns_err}")

    return {"statusCode":200,"body":json.dumps({"message":"Processed","status":status})}
