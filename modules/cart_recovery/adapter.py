"""Read-only status of the pre-existing central cart recovery workflow.

No workflow executions, publications, notifications or email sends. Configuration
requires a narrowly scoped n8n API key with workflow:read and execution:list.
"""
import json
import os
from urllib.parse import urlencode
from urllib.request import Request,urlopen

N8N_BASE_URL="http://upexflow_n8n:5678"
WORKFLOW_ID="8Kec6spIZNg1RPBf"
WORKFLOW_NAME="UpexFlow | Recuperação de carrinhos — CENTRAL HOTMART"


def read_status(fetch=urlopen,api_key=None):
    token=api_key if api_key is not None else os.environ.get("INTELLIGENCE_N8N_READ_API_KEY","")
    base={"source":"n8n_public_api","workflow_id":WORKFLOW_ID,"workflow_name":WORKFLOW_NAME,
          "owner":"existing_n8n","automations_duplicated":False}
    if not token:
        return {**base,"available":False,"reason":"read_only_api_key_not_configured",
                "live_active":None,"last_execution":None}
    def get(path):
        req=Request(N8N_BASE_URL+path,headers={"X-N8N-API-KEY":token,
                    "Accept":"application/json","User-Agent":"UpexFlowIntelligence/monitoring"})
        with fetch(req,timeout=6) as response:
            raw=response.read(250001)
        if len(raw)>250000:
            raise ValueError("unexpected_n8n_response_size")
        return json.loads(raw)
    try:
        workflow=get("/api/v1/workflows/"+WORKFLOW_ID)
        if not isinstance(workflow,dict) or workflow.get("id")!=WORKFLOW_ID:
            raise ValueError("unexpected_workflow")
        results=get("/api/v1/executions?"+urlencode({"workflowId":WORKFLOW_ID,"limit":5}))
        rows=results.get("data",[]) if isinstance(results,dict) else []
        executions=[]
        for item in rows[:5]:
            if isinstance(item,dict) and str(item.get("workflowId"))==WORKFLOW_ID:
                executions.append({"id":str(item.get("id",""))[:35],
                                   "status":str(item.get("status","unknown"))[:20],
                                   "startedAt":str(item.get("startedAt") or "")[:40]})
        return {**base,"available":True,"live_active":workflow.get("active") is True,
                "updated_at":str(workflow.get("updatedAt") or "")[:40],
                "last_execution":executions[0] if executions else None,
                "recent_executions":executions,"state":"read_only"}
    except (OSError,ValueError,TypeError,KeyError,TimeoutError,json.JSONDecodeError):
        return {**base,"available":False,"reason":"n8n_read_unavailable",
                "live_active":None,"last_execution":None}
