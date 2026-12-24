import requests, json, sys
BASE='https://www.nps.gov/airwebcams/'
def day(code, mdy):
    s={"SearchID":None,"Save":False,"Operand":{"LeftOperand":{"MatchType":"Exact","Term":"LocationCode","Attribute":code},"RightOperand":{"CompareType":"=","Term":"ImageCreateDate","Attribute":mdy},"Operator":"AND"},"QueryID":None,"ActionFilter":"Search","CacheResults":False,"RoleFilter":None,"SubmitterFilter":None,"StatusFilter":"Active","SortTerms":[{"Term":"CreateDate","Ascending":True}],"PageSize":300,"ResultTerms":["ImageCreateDate","CustomTextFields","CustomNumberFields","AdditionalMetadata"],"CurrentPage":1,"PageCount":0}
    r=requests.post(BASE+'api/Search/Execute',json=s,headers={'Accept':'application/json'},timeout=90)
    return r
if __name__=='__main__':
    r=day('yose',sys.argv[1]); print(r.status_code,len(r.content)); 
    j=r.json(); print(json.dumps(j)[:3000])
