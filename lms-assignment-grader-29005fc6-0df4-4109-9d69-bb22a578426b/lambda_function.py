import json,boto3,os,re,math,time
from collections import Counter

REGION=os.environ.get("REGION","ap-south-1")
ASSIGNMENTS_TABLE=os.environ.get("ASSIGNMENTS_TABLE","lms-assignments")

CONCEPT_KEYWORDS={
    "machine_learning":["machine_learning","supervised","unsupervised","neural network","model","training","dataset","algorithm","classification","regression","clustering"],
    "cloud_computing":["cloud","aws","azure","gcp","serverless","lambda","s3","ec2","api gateway","microservice","scalability"],
    "databases":["database","sql","nosql","dynamodb","table","query","index","schema","primary key","partition"],
    "networking":["vpc","subnet","nat","cidr","routing","firewall","security group","load balancer","dns","http","https"],
    "programming":["function","variable","loop","class","object","api","json","python","javascript","code","algorithm"],
    "ai":["artificial intelligence","deep learning","nlp","natural language","sentiment","prediction","model","accuracy","training","feature"],
}

POSITIVE_WORDS=["understand","clear","correct","accurate","effective","efficient","excellent","good","great","important","key","main","primary","significant","strong","useful","valuable","well","demonstrate","explain","prove","show","support","achieve","improve","optimize","enhance","solve","implement","design","create","build","develop"]
NEGATIVE_WORDS=["wrong","incorrect","error","mistake","fail","bad","poor","unclear","confusing","difficult","problem","issue","unable","cannot","not"]

def rule_based_sentiment(text):
    tl=text.lower()
    words=re.sub(r"[^a-z ]"," ",tl).split()
    pos=sum(1 for w in words if w in POSITIVE_WORDS)
    neg=sum(1 for w in words if w in NEGATIVE_WORDS)
    if pos>neg+1:
        return "POSITIVE"
    elif neg>pos:
        return "NEGATIVE"
    return "NEUTRAL"

def extract_keywords(text):
    text_lower=text.lower()
    text_clean=re.sub(r"[^a-z0-9 ]"," ",text_lower)
    words=text_clean.split()
    return words,text_lower

def score_answer(answer_text,topic=None):
    words,text_lower=extract_keywords(answer_text)
    word_count=len(words)
    matched_concepts=[]
    concept_scores={}
    for domain,keywords in CONCEPT_KEYWORDS.items():
        hits=[kw for kw in keywords if kw in text_lower]
        if hits:
            matched_concepts.extend(hits)
            concept_scores[domain]=len(hits)
    length_score=min(30,word_count//5)
    concept_score=min(50,len(set(matched_concepts))*5)
    sentences=re.split(r"[.!?]",answer_text)
    sentences=[s.strip() for s in sentences if len(s.strip())>10]
    structure_score=min(20,len(sentences)*4)
    total_score=int(length_score+concept_score+structure_score)
    total_score=max(0,min(100,total_score))
    if total_score>=80:
        feedback="Excellent answer! Strong use of key concepts and well-structured explanation."
    elif total_score>=60:
        feedback="Good answer. You cover the core concepts and provide reasonable detail."
    elif total_score>=40:
        feedback="Fair answer. Try to expand on the core concepts and provide more detail."
    else:
        feedback="Needs improvement. Review the topic and include key technical concepts in your answer."
    return {"score":total_score,"matched_concepts":list(set(matched_concepts))[:10],"feedback":feedback,"word_count":word_count,"concept_domains":[k for k,v in concept_scores.items()]}

def lambda_handler(event,context):
    ddb=boto3.client("dynamodb",region_name=REGION)
    try:
        body=json.loads(event.get("body","{}")) if isinstance(event.get("body"),str) else event.get("body",event)
    except:
        body=event
    student_id=body.get("student_id","unknown")
    answer_text=body.get("answer",body.get("answer_text",""))
    assignment_id=body.get("assignment_id",f"asgn-{int(time.time())}")
    topic=body.get("topic",None)
    if not answer_text:
        return {"statusCode":400,"body":json.dumps({"error":"answer field is required"})}
    result=score_answer(answer_text,topic)
    # Rule-based sentiment (no Comprehend needed)
    sentiment=rule_based_sentiment(answer_text)
    result["sentiment"]=sentiment
    result["scoring_method"]="rule_based_keyword_matching"
    if sentiment=="POSITIVE":
        result["score"]=min(100,result["score"]+3)
    # Save to DynamoDB
    try:
        ddb.put_item(
            TableName=ASSIGNMENTS_TABLE,
            Item={
                "assignment_id":{"S":assignment_id},
                "student_id":{"S":student_id},
                "score":{"N":str(result["score"])},
                "feedback":{"S":result["feedback"]},
                "matched_concepts":{"S":json.dumps(result["matched_concepts"])},
                "sentiment":{"S":result["sentiment"]},
                "timestamp":{"S":str(int(time.time()))}
            }
        )
    except Exception as ddb_err:
        result["db_warning"]=str(ddb_err)
    response_body={
        "assignment_id":assignment_id,
        "student_id":student_id,
        "score":result["score"],
        "matched_concepts":result["matched_concepts"],
        "feedback":result["feedback"],
        "concept_domains":result.get("concept_domains",[]),
        "sentiment":result["sentiment"],
        "scoring_method":result["scoring_method"],
        "word_count":result["word_count"]
    }
    return {"statusCode":200,"headers":{"Content-Type":"application/json","Access-Control-Allow-Origin":"*"},"body":json.dumps(response_body)}
