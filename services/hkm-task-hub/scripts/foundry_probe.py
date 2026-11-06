"""Read-only authenticated Foundry route probe, no task data or inference calls."""
import json
import subprocess
import urllib.request
import urllib.error

def token(audience):
    cmd=["cmd.exe","/d","/c","az","account","get-access-token",
        "--resource",audience,"--output","json"]
    p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=35)
    if p.returncode:
        raise RuntimeError("Azure CLI credential unavailable (details hidden)")
    return json.loads(p.stdout)["accessToken"]

targets=[
("project_models", "https://tech-hls.services.ai.azure.com/api/projects/proj-default/openai/v1/models", "https://ai.azure.com/"),
("project_root", "https://tech-hls.services.ai.azure.com/api/projects/proj-default", "https://ai.azure.com/"),
("account_models", "https://tech-hls.openai.azure.com/openai/v1/models", "https://cognitiveservices.azure.com/"),
("account_deployments","https://tech-hls.openai.azure.com/openai/deployments?api-version=2024-10-21","https://cognitiveservices.azure.com/")
]
for name,url,aud in targets:
    try:
        request=urllib.request.Request(url,headers={"Authorization":"Bearer "+token(aud)},method="GET")
        with urllib.request.urlopen(request,timeout=15) as response:
            out={"test":name,"status":response.status,"content_type":response.headers.get("Content-Type","")[:80]}
    except urllib.error.HTTPError as ex:
        out={"test":name,"status":ex.code,"content_type":ex.headers.get("Content-Type","")[:80]}
    except Exception as ex:
        out={"test":name,"error_type":type(ex).__name__}
    print(json.dumps(out),flush=True)
