# Vacation Planner Lambda (Bedrock AgentCore)

```python
import json
import boto3
import uuid
import os

def lambda_handler(event, context):
    region = os.environ.get('AWS_REGION', 'us-west-2')
    client = boto3.client('bedrock-agentcore', region_name=region)

    user_input = event.get('prompt', 'Tokyo')
    if isinstance(event.get('body'), str):
        try:
            body_json = json.loads(event['body'])
            user_input = body_json.get('prompt', user_input)
        except json.JSONDecodeError:
            pass

    payload = json.dumps({"topic": user_input}).encode()
    session_id = f"session-{str(uuid.uuid4()).replace('-', '')}"[:36]

    print(f"Invoking AgentCore with prompt: {user_input}, session: {session_id}")

    try:
        response = client.invoke_agent_runtime(
            agentRuntimeArn="arn:aws:bedrock-agentcore:us-west-2:<YOUR_AWS_ACCOUNT_ID>:runtime/<YOUR_RUNTIME_ID>",
            runtimeSessionId=session_id,
            payload=payload,
            qualifier="vacation_planner01",
        )

        completion = ""
        if "text/event-stream" in response.get("contentType", ""):
            for line in response["response"].iter_lines(chunk_size=10):
                if line:
                    line = line.decode("utf-8")
                    if line.startswith("data: "):
                        completion += line[6:]
        elif response.get("contentType") == "application/json":
            for chunk in response.get("response", []):
                completion += chunk.decode('utf-8')

        return {
            'statusCode': 200,
            'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({'result': completion, 'session_id': session_id})
        }

    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({'error': str(e)})
        }
```

## Key fixes from original

| Issue | Before | After |
|-------|--------|-------|
| Wrong boto3 client | `bedrock-agent-runtime` | `bedrock-agentcore` |
| Wrong method | `invoke_agent()` | `invoke_agent_runtime()` |
| Payload type | `json.dumps(...)` (str) | `json.dumps(...).encode()` (bytes) |
| Response parsing | `response["completion"]` | `response["response"].iter_lines()` |
| Payload built too early | Before parsing `event['body']` | After parsing `event['body']` |
