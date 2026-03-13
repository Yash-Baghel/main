from typing import Annotated, TypedDict

from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
import operator
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool
from langgraph_supervisor import create_supervisor
from langgraph.prebuilt import create_react_agent
import requests
import json
from requests.structures import CaseInsensitiveDict
from langchain_google_genai import ChatGoogleGenerativeAI
from responseinsert import insert_langchain_json

# 1. Define the Graph State (same as before)
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]

RAPIDAPI_KEY = "d857e72ab9msh5fadf58e3968d4ep148671jsn1bc8eea221c9"
OPENWEATHERMAP_API_KEY = "c6e6e4f39319819c7983ae9e3e626314"

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash-preview-05-20",
    google_api_key="AIzaSyBo4a3W2yzFg_YMdIBSYgKIBn6JDnf2Gc4"
)

# writing code for weather tool which uses a weather API
@tool
def get_current_weather(city: str, units: str = "metric") -> str:
    """
    Fetches the current weather conditions for a specified city using OpenWeatherMap.
    Returns temperature, main weather condition, and description.

    Args:
        city (str): The name of the city (e.g., "London", "New York", "Chennai").
        units (str): The unit system for temperature. 'metric' for Celsius (default),
                     'imperial' for Fahrenheit, or 'standard' for Kelvin.
    """
    print("---------------------inside weather detail------------------------")
    base_url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": city,
        "units": units,
        "appid": OPENWEATHERMAP_API_KEY
    }
    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status() # Raise an HTTPError for bad responses (4xx or 5xx)
        data = response.json()

        if data.get("cod") == 200:
            main_data = data.get("main", {})
            weather_data = data.get("weather", [{}])[0]
            temp = main_data.get("temp")
            feels_like = main_data.get("feels_like")
            humidity = main_data.get("humidity")
            description = weather_data.get("description")
            main_condition = weather_data.get("main")
            city_name_from_api = data.get("name") # Use city name from API response for accuracy

            unit_symbol = "°C" if units == "metric" else ("°F" if units == "imperial" else "K")

            return (
                f"Current weather in {city_name_from_api}: "
                f"{temp}{unit_symbol} (feels like {feels_like}{unit_symbol}), "
                f"Conditions: {main_condition} - {description}, "
                f"Humidity: {humidity}%."
            )
        else:
            return f"Error from OpenWeatherMap API for {city}: {data.get('message', 'Unknown error')} (Code: {data.get('cod')})"
    except requests.exceptions.HTTPError as e:
        status_code = e.response.status_code
        if status_code == 404:
            return f"City '{city}' not found by OpenWeatherMap. Please check the spelling."
        elif status_code == 401:
            return "OpenWeatherMap API Key is invalid or expired. Please check your key."
        else:
            return f"HTTP error from OpenWeatherMap API for {city}: {e}"
    except requests.exceptions.ConnectionError as e:
        return f"Connection error to OpenWeatherMap API: {e}. Please check your internet connection."
    except requests.exceptions.Timeout as e:
        return f"Timeout error with OpenWeatherMap API: {e}."
    except json.JSONDecodeError:
        return f"Failed to decode JSON from OpenWeatherMap API response for {city}."
    except Exception as e:
        return f"An unexpected error occurred with OpenWeatherMap API for {city}: {e}"

@tool
def get_country_detail(country_name: str) -> str:
    """
    Retrieves major cities in a given country using RapidAPI's Country-State-City Search API.
    Supports only India and United States.
    """
    print("---------------------inside country detail------------------------")
    try:
        headers = CaseInsensitiveDict()
        headers["x-rapidapi-host"] = "country-state-city-search-rest-api.p.rapidapi.com"
        headers["x-rapidapi-key"] = RAPIDAPI_KEY

        country_code_map = {
            "India": "IN",
            "United States": "US",
            "America": "US"
        }

        code = country_code_map.get(country_name)
        if not code:
            return f"Country '{country_name}' is not supported currently."

        url = f"https://country-state-city-search-rest-api.p.rapidapi.com/cities-by-countrycode?countrycode={code}"
        resp = requests.get(url, headers=headers)
        resp.raise_for_status()
        cities = resp.json()

        if not cities:
            return f"No cities found for {country_name}. Try a different country."

        sample_cities = ", ".join(city.get("name") for city in cities[:5])
        return f"{country_name} has cities like: {sample_cities}. Total found: {len(cities)}."
    except Exception as e:
        return f"Sorry, I encountered an error while retrieving information about {country_name}: {e}"

# 2. Create Worker Agents (using create_react_agent for simplicity)
# These agents will use the tools we defined

"""
This agent uses the OpenWeatherMap API to fetch current weather information for a specified city.
"""
weather_agent_node = create_react_agent(
    model=llm,
    tools=[get_current_weather],
    prompt=ChatPromptTemplate.from_messages([
        ("system", "You are a weather agent. Use the 'get_current_weather' tool to find weather information."),
        ("human", "{messages}"),
    ]),
    name="weather_agent", 
)

"""
This agent uses the Country-State-City Search API to fetch details about a specified country.
"""
country_agent_node = create_react_agent(
    model=llm,
    tools=[get_country_detail],
    prompt=ChatPromptTemplate.from_messages([
        ("system", "You are a country information agent. Use the 'get_country_detail' tool to find country information."),
        ("human", "{messages}"),
    ]),
    name="country_agent",
)

# 3. Create the Supervisor Workflow using create_supervisor
supervisior_agent = create_supervisor(
    agents=[weather_agent_node, country_agent_node],
    model=llm,
    prompt=(
        "You are a smart team supervisor managing a weather agent and a country information agent. "
        "Your goal is to direct user queries to the most appropriate agent or to finish the task."
        "When the user asks for weather information, use the 'weather_agent'."
        "When the user asks for country information, use the 'country_agent'."
        "If you have completed the user's request or if the request is not suitable for any agent, "
    ),
    # output_mode="final"
    # Optional: Customize output mode if needed. Default is 'last_message'.
    output_mode="full_history",
)

# Compile the graph
app = supervisior_agent.compile()

# 4. Invoke the Graph
from langchain_core.messages import HumanMessage, AIMessage

chat_history = []

print("You can now chat with your agents. Type 'exit' to stop.\n")

while True:
    user_input = input("You: ")
    if user_input.lower() in ["exit", "quit"]:
        break

    # Add user's message
    chat_history = [HumanMessage(content=user_input)]

    try:
        final_state = None
        for state in app.stream({"messages": chat_history}, config={"recursion_limit": 30}):
            final_state = state

        print("Processing complete. Final state:", final_state)
        insert_langchain_json(final_state)

        if final_state and "supervisor" in final_state:
            messages = final_state["supervisor"].get("messages", [])

            last_msg = next(
                (
                    m.content
                    for m in reversed(messages)
                    if isinstance(m, AIMessage)
                    and m.content.strip()
                    and not m.additional_kwargs.get("function_call")
                ),
                None
            )

            if last_msg:
                print(f"Assistant: {last_msg}")
            else:
                print("Assistant: [No response message found]")

        else:
            print("Assistant: [Unexpected supervisor output]")

    except Exception as e:
        print(f"Assistant: An error occurred: {e}")