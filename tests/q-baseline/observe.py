"""Collect native fault outcomes without altering the injected schedule."""
import json


def record(handler,cmd,slot,aux,requested,data,status,result,mem):
    event = dict(case=handler.scenario,slot=slot,cmd=cmd,aux=aux if cmd>=64 or cmd==3 else None,
                 request=requested,input=data.hex(),status=status,count=len(result),
                 output=result.hex() if cmd in (5,7) else '',
                 dvstat=mem[746:750] if cmd==13 else None)
    with open('cio.jsonl','a') as f:
        print(json.dumps(event),file=f)
