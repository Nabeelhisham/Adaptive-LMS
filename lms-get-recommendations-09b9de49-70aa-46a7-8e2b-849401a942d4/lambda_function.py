import json,boto3,os,time

REGION=os.environ.get("REGION","ap-south-1")
COURSES_TABLE=os.environ.get("COURSES_TABLE","lms-courses")
PROGRESS_TABLE=os.environ.get("PROGRESS_TABLE","lms-student-progress")

DIFFICULTY_PROGRESSION={"beginner":"intermediate","intermediate":"advanced","advanced":"advanced"}

def lambda_handler(event,context):
    ddb=boto3.client("dynamodb",region_name=REGION)
    path_params=event.get("pathParameters") or {}
    student_id=path_params.get("student_id") or event.get("student_id","unknown")

    # Step 1: Get student progress from DynamoDB
    completed_course_ids=set()
    avg_score=50
    try:
        progress_resp=ddb.query(
            TableName=PROGRESS_TABLE,
            KeyConditionExpression="student_id = :sid",
            ExpressionAttributeValues={':sid': {'S': student_id}},
            Limit=50
        )
        items=progress_resp.get("Items",[])
        # Extract course IDs from course_module_id (e.g. cloud-101-a1 -> cloud-101)
        for item in items:
            cmi=item.get("course_module_id",{}).get("S","")
            if cmi:
                # course prefix is everything except the last -xx part
                parts=cmi.rsplit("-",1)
                completed_course_ids.add(parts[0] if len(parts)>1 else cmi)
        # score stored as String type
        scores=[]
        for item in items:
            sv=item.get("score",{})
            raw=sv.get("S") or sv.get("N")
            if raw:
                try:
                    scores.append(float(raw))
                except:
                    pass
        avg_score=sum(scores)/len(scores) if scores else 50
    except Exception as e:
        print(f"Progress fetch error: {e}")
        completed_course_ids,avg_score=set(),50

    # Step 2: Determine student level from avg score
    if avg_score>=75:
        student_level="advanced"
    elif avg_score>=50:
        student_level="intermediate"
    else:
        student_level="beginner"

    # Step 3: Get all courses from DynamoDB
    try:
        all_courses=ddb.scan(TableName=COURSES_TABLE,Limit=50)
        courses=all_courses.get("Items",[])
    except Exception as e:
        print(f"Courses fetch error: {e}")
        courses=[]

    # Step 4: Filter & rank courses (rule-based, no Personalize needed)
    recommendations=[]
    for course in courses:
        cid=course.get("course_id",{}).get("S","")
        # skip META/index records
        if not cid or course.get("module_id",{}).get("S","")=="META":
            continue
        # skip already-completed courses
        if cid in completed_course_ids:
            continue
        c_level=course.get("level",{}).get("S","beginner").lower()
        c_title=course.get("title",{}).get("S","Course")
        c_topic=course.get("description",{}).get("S","")
        # Scoring: reward same-level and next-level courses
        rec_score=0
        if c_level==student_level:
            rec_score+=40
        elif c_level==DIFFICULTY_PROGRESSION.get(student_level):
            rec_score+=30
        elif c_level=="beginner":
            rec_score+=10
        # Bonus for enrollment popularity
        enrolled=int(course.get("enrolled",{}).get("N",0) or 0)
        rec_score+=min(20,enrolled//10)
        recommendations.append({"course_id":cid,"title":c_title,"topic":c_topic,"difficulty":c_level,"rec_score":rec_score,"reason":f"Recommended for {student_level} level (avg score: {int(avg_score)})"})

    # Sort by rec_score desc, take top 5
    recommendations.sort(key=lambda x:x["rec_score"],reverse=True)
    top_recs=recommendations[:5]

    # Fallback if no courses in DB
    if not top_recs:
        top_recs=[
            {"course_id":"c001","title":"Introduction to Cloud Computing","difficulty":"beginner","reason":"Start here"},
            {"course_id":"c002","title":"AWS Lambda Deep Dive","difficulty":"intermediate","reason":"Build on basics"},
            {"course_id":"c003","title":"Serverless Architecture","difficulty":"advanced","reason":"Master the stack"},
        ]

    return {
        "statusCode":200,
        "headers":{"Content-Type":"application/json","Access-Control-Allow-Origin":"*"},
        "body":json.dumps({
            "student_id":student_id,
            "student_level":student_level,
            "avg_score":round(avg_score,1),
            "completed_courses":list(completed_course_ids),
            "recommendations":top_recs,
            "engine":"dynamodb_rule_based"
        })
    }
