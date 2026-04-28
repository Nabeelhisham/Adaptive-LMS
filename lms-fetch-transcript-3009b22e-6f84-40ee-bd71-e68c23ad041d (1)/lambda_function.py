import json,boto3,os,re,time
def lambda_handler(event,context):
    path_params=event.get("pathParameters") or {}
    video_id=path_params.get("video_id","unknown")
    s3=boto3.client("s3")
    bucket=os.environ.get("TRANSCRIPTS_BUCKET","adaptive-lms-transcripts-148274106404")
    keys=[f"transcripts/{video_id}.json",f"transcripts/{video_id}.txt",f"{video_id}.txt",f"video_{video_id}.txt",f"videos_video_{video_id}.txt"]
    for key in keys:
        try:
            obj=s3.get_object(Bucket=bucket,Key=key)
            content=obj["Body"].read()
            try:
                transcript=json.loads(content)
            except:
                transcript={"transcript_text":content.decode("utf-8"),"source":"manual_upload","video_id":video_id}
            return {"statusCode":200,"headers":{"Access-Control-Allow-Origin":"*"},"body":json.dumps({"transcript":transcript,"video_id":video_id,"source":"S3"})}
        except:
            continue
    ph=_gen(video_id)
    try:
        s3.put_object(Bucket=bucket,Key=f"transcripts/{video_id}.json",Body=json.dumps(ph),ContentType="application/json")
    except:
        pass
    return {"statusCode":200,"headers":{"Access-Control-Allow-Origin":"*"},"body":json.dumps({"transcript":ph,"video_id":video_id,"source":"generated_placeholder","note":"Placeholder. Upload .txt to S3 to replace."})}
def _gen(vid):
    topic=re.sub(r"[_-]"," ",vid).strip()
    segs=[{"start":"00:00","end":"02:30","text":f"Introduction to {topic}. Auto-generated placeholder transcript."},{"start":"02:30","end":"05:00","text":f"Key concepts of {topic}. Upload a .txt file to S3 for accurate content."},{"start":"05:00","end":"08:00","text":f"Applications of {topic}. Review the quiz to test understanding."},{"start":"08:00","end":"10:00","text":f"Summary of {topic}. Continue to next module."}]
    return {"video_id":vid,"topic":topic,"generated_at":int(time.time()),"is_placeholder":True,"full_text":" ".join(s["text"] for s in segs),"segments":segs}
