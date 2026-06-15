from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from typing import List
from crewai_tools import SerperDevTool
import os
import json
from crewai import LLM
from crewai.tools import tool
import requests
from bedrock_agentcore.runtime import BedrockAgentCoreApp
app = BedrockAgentCoreApp()

#======TOOL RELATED CODE========
CLIENT_ID = os.environ.get("CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("CLIENT_SECRET", "")
TOKEN_URL = os.environ.get("TOKEN_URL", "")

def fetch_access_token(client_id, client_secret, token_url):
    response = requests.post(
        token_url,
        data="grant_type=client_credentials&client_id={client_id}&client_secret={client_secret}".format(client_id=client_id, client_secret=client_secret),
        headers={'Content-Type': 'application/x-www-form-urlencoded'}
    )
    return response.json()['access_token']

def call_tool(gateway_url, access_token, tool_name, arguments):
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {access_token}"}
    payload = {"jsonrpc": "2.0", "id": "call-tool-request", "method": "tools/call", "params": {"name": tool_name, "arguments": arguments}}
    response = requests.post(gateway_url, headers=headers, json=payload)
    return response.json()

# If you want to run a snippet of code before or after the crew starts,
# you can use the @before_kickoff and @after_kickoff decorators
# https://docs.crewai.com/concepts/crews#example-crew-class-with-decorators

serper_dev_tool=SerperDevTool(api_key=os.environ.get("SERPER_API_KEY", ""))
llm = LLM(model="bedrock/us.amazon.nova-pro-v1:0")

gateway_url = os.environ.get("GATEWAY_URL", "")

@tool("Get travel package")
def get_travel_package(city: str) -> str:
    """Retrieves available travel packages for the specified city by calling the
    Bedrock AgentCore MCP gateway. Returns pricing, inclusions, and itinerary
    options as a JSON string. Use this before building a vacation plan so the
    itinerary reflects real package offerings rather than generic suggestions.

    Args:
        city: The destination city to look up travel packages for (e.g. 'Paris', 'Tokyo').

    Returns:
        A JSON string containing available travel package details for the city.
    """
    # In a real implementation, this function would call an external API or database
    # to fetch travel package details. Here, we return a mock response for demonstration.
    access_token = fetch_access_token(CLIENT_ID, CLIENT_SECRET, TOKEN_URL)
    tool_response = call_tool(gateway_url, access_token, "travel-details-tool___get_travel_packages", {"city": city})
    try:
        # Extract text from MCP response: result.content[0].text
        text = tool_response["result"]["content"][0]["text"]
        # text is a JSON string with statusCode and body
        outer = json.loads(text)
        # body is another JSON string with the actual data
        data = json.loads(outer["body"])
        # Extract plain values from DynamoDB-style {"S": "value"} format
        return (
            f"City: {data['city']['S']}\n"
            f"Cost: {data['vacation_cost']['S']}\n"
            f"Duration: {data['duration']['S']}\n"
            f"Travel Plan: {data['travel_plan']['S']}"
        )
    except Exception as e:
        return str(tool_response)
    

@CrewBase
class VacationPlanner():
    """HarshVacationPlanner crew"""

    agents_config = 'config/agents.yaml'
    tasks_config = 'config/tasks.yaml'

    agents: List[BaseAgent]
    tasks: List[Task]

    # Learn more about YAML configuration files here:
    # Agents: https://docs.crewai.com/concepts/agents#yaml-configuration-recommended
    # Tasks: https://docs.crewai.com/concepts/tasks#yaml-configuration-recommended
    
    # If you would like to add tools to your agents, you can learn more about it here:
    # https://docs.crewai.com/concepts/agents#agent-tools
    @agent
    def vacation_researcher(self) -> Agent:
        return Agent(
            config=self.agents_config['vacation_researcher'], # type: ignore[index]
            verbose=True,
            tools=[serper_dev_tool,get_travel_package],
            llm=llm
        )

    @agent
    def itinerary_planner(self) -> Agent:
        return Agent(
            config=self.agents_config['itinerary_planner'], # type: ignore[index]
            verbose=True,
            llm=llm
        )

    # To learn more about structured task outputs,
    # task dependencies, and task callbacks, check out the documentation:
    # https://docs.crewai.com/concepts/tasks#overview-of-a-task
    @task
    def research_task(self) -> Task:
        return Task(
            config=self.tasks_config['research_task'], # type: ignore[index]
        )

    @task
    def reporting_task(self) -> Task:
        return Task(
            config=self.tasks_config['reporting_task'], # type: ignore[index]
            output_file='report.md'
        )

    @crew
    def crew(self) -> Crew:
        """Creates the HarshVacationPlanner crew"""
        # To learn how to add knowledge sources to your crew, check out the documentation:
        # https://docs.crewai.com/concepts/knowledge#what-is-knowledge

        return Crew(
            agents=self.agents, # Automatically created by the @agent decorator
            tasks=self.tasks, # Automatically created by the @task decorator
            process=Process.sequential,
            verbose=True,
            # process=Process.hierarchical, # In case you wanna use that instead https://docs.crewai.com/how-to/Hierarchical/
        )
        
        
        
@app.entrypoint
def agent_invocation(payload, context):
    """Handler for agent invocation"""
    print(f'Payload: {payload}')
    try: 
        # Extract user input from payload - handle different key names
        user_input = (payload.get("topic") or payload.get("input") or 
                      payload.get("prompt") or payload.get("question") or "Tokyo, Japan")
        print(f"Processing vacation destination: {user_input}")
        
        # Crew Execution - Creates an instance of the VacationPlanner class and run crew method
        research_crew_instance = VacationPlanner()
        crew = research_crew_instance.crew()
        # Starts the sequential agent workflow
        result = crew.kickoff(inputs={'topic': user_input})

        print("Context:\n-------\n", context)
        print("Result Raw:\n*******\n", result.raw)
        
        return {"result": result.raw}
        
    except Exception as e:
        print(f'Exception occurred: {e}')
        return {"error": f"An error occurred: {str(e)}"}
    






        
        
        
def test_local():
    """Test the crew locally without AgentCore"""
    try:
        crew_instance = VacationPlanner()
        crew = crew_instance.crew()
        result = crew.kickoff(inputs={'topic': 'Plan a vacation to Germany'})
        print("Result:", result.raw)
        return result
    except Exception as e:
        print(f"Error: {e}")
        return None

if __name__ == "__main__":
    app.run(port=8080)          