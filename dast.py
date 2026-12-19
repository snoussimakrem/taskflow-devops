"""Small non-destructive black-box scan of the local demo."""
import httpx
import sys

client = httpx.Client(trust_env=False,base_url="http://127.0.0.1:"+str(int(sys.argv[1]) if len(sys.argv)>1 else 8000))
cases = [
    ("GET","/health",None,200),
    ("GET","/tasks",None,200),
    ("GET","/missing",None,404),
    ("PUT","/tasks",None,405),
    ("POST","/tasks",{"title":" "},422),
    ("POST","/tasks",{"title":"x"*121},422),
    ("POST","/tasks",{"title":"ok","admin":True},422),
    ("PATCH","/tasks/invalid",{"done":True},422),
    ("PATCH","/tasks/1",{"done":"invalid"},422),
]
failed=0
for method,path,data,expected in cases:
    r=client.request(method,path,json=data)
    ok=(r.status_code==expected and "Traceback" not in r.text
        and r.headers.get("X-Content-Type-Options")=="nosniff"
        and r.headers.get("X-Frame-Options")=="DENY")
    failed+=int(not ok)
    print("PASS" if ok else "FAIL",method,path,r.status_code,r.headers.get("X-Request-ID"))
print(f"{len(cases)} probes, {failed} failed")
sys.exit(bool(failed))
