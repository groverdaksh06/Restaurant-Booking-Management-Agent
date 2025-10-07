from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage,AIMessage
from langchain_core.prompts import load_prompt
from langchain_groq import ChatGroq  
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import InMemorySaver
from typing import Literal, TypedDict ,Annotated
from typing_extensions import NotRequired
from pydantic_models import ClassificationSchema,SQLQuerySchema,QueryEvaluator,infoCollectorSchema,Booking_slot_checker_schema,DatetimeFormatterSchema
from datetime import date , time , datetime
from dateutil import parser
from tools import mytools
from dotenv import load_dotenv
import re

load_dotenv()

classify_prompt = load_prompt("classification_prompt.json")
select_prompt = load_prompt("select_query_prompt.json")
query_evaluator_prompt = load_prompt("query_evaluator_prompt.json")
query_optimizer_prompt = load_prompt("query_optimizer_prompt.json")
info_collector_prompt = load_prompt("info_collector_prompt.json")
info_checker_prompt = load_prompt("info_checker_prompt.json")
booking_slot_checker_prompt = load_prompt("booking_slot_checker_prompt.json")
insert_query_prompt = load_prompt("insert_query_prompt.json")
datetime_formatter_prompt = load_prompt("datetime_formatter_prompt.json")

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
llm_classifier = llm.with_structured_output(ClassificationSchema)
llm_query = llm.with_structured_output(SQLQuerySchema)
llm_evaluator = llm.with_structured_output(QueryEvaluator)
llm_info_collector = llm.with_structured_output(infoCollectorSchema)
llm_checker = llm.with_structured_output(Booking_slot_checker_schema)
llm_formatter = llm.with_structured_output(DatetimeFormatterSchema)
llm_with_tools = llm.bind_tools(mytools)


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    query_intent: Literal['Book', 'Cancel','INFOcollector','chatbot']
    booker_name: str | None
    num_persons: NotRequired[Annotated[str, "default='not mentioned'"]]
    booking_time: time | None
    booking_date: date | None
    info_completed: Literal['Yes', 'No']
    query: str
    query_operation: Literal['select', 'insert','delete']
    query_feedback: str
    query_approved: Literal['Yes', 'No']
    tool_called_by: Literal["chatbot","Query Executor"]
    available_times: list[int]
    booking_confirm: Literal["yes","no"]
    

def agent(state: ChatState) -> ChatState:
    messages = state['messages']
    intent  = llm_classifier.invoke(classify_prompt.invoke({"user_query": messages[-1].content})).intent
    return {'query_intent':intent}

def router(state: ChatState) -> Literal['Check Availability','Cancel Reservation','chatbot','INFO COllector']:
    if state['query_intent'] == 'Book':
        return 'Check Availability'
    elif state['query_intent'] == 'Cancel':
        return 'Cancel Reservation'
    elif state['query_intent'] == 'INFOcollector':
        return 'INFO COllector'
    else:
        return 'chatbot'
    
def info_collector(state: ChatState) -> ChatState:
    messages = state['messages']
    Booking_info = llm_info_collector.invoke(info_collector_prompt.invoke({"user_message": messages,"booker_name": state.get('booker_name',None),"booking_date": state.get('booking_date',None),"booking_time": state.get('booking_time',None),"num_persons": state.get('num_persons',"not mentioned")}))
    def normalize(value):
        if value in (None, "None", "", "null", "Null"):
            return None
        return value
    return {'booker_name':normalize(Booking_info.booker_name),'num_persons':normalize(Booking_info.num_persons),'booking_time':normalize(Booking_info.booking_time),'booking_date':normalize(Booking_info.booking_date)}

def info_checker(state: ChatState) -> ChatState:
    if state.get('booker_name',None) is None or state.get('booking_date',None) is None or state.get('booking_time',None) is None:
        response = llm.invoke(info_checker_prompt.invoke({"booker_name": state.get('booker_name',None),"booking_date": state.get('booking_date',None),"booking_time": state.get('booking_time',None)}))
        return {'messages':[response],'info_completed':'no'}
    else:
        datentime = llm_formatter.invoke(datetime_formatter_prompt.invoke({"booking_date": state['booking_date'],"booking_time": state['booking_time']}))
        return {'messages':[AIMessage(content="All information collected. Proceed to booking.")],'info_completed':'yes','booking_date':datentime.formatted_date,'booking_time':datentime.formatted_time}

    
def info_checker_router(state: ChatState) -> Literal['__end__','Check Availability']:
    if state['info_completed'] == 'yes':
        return 'Check Availability'
    else:
        return '__end__'

def chatbot(state: ChatState) -> ChatState:
    messages = state['messages']
    response = llm_with_tools.invoke(messages)
    return {'messages':[response], 'tool_called_by':'chatbot'}

def checkAvailability(state: ChatState) -> ChatState:
    messages = state['messages']
    Booking_info = llm_info_collector.invoke(info_collector_prompt.invoke({"user_message": messages,"booker_name": state.get('booker_name',None),"booking_date": state.get('booking_date',None),"booking_time": state.get('booking_time',None),"num_persons": state.get('num_persons',"not mentioned")}))
    def normalize(value):
        if value in (None, "None", "", "null", "Null"):
            return None
        return value
    sql_query = llm_query.invoke(select_prompt.invoke({"user_query": messages})).query
    datentime = llm_formatter.invoke(datetime_formatter_prompt.invoke({"booking_date": Booking_info.booking_date,"booking_time": Booking_info.booking_time}))
    return {'booker_name':normalize(Booking_info.booker_name),'num_persons':normalize(Booking_info.num_persons),'booking_time':datentime.formatted_time,'booking_date':datentime.formatted_date,'query':sql_query,'query_operation':'select'}


def query_evaluator(state: ChatState) -> ChatState:
    messages = state['messages']
    sql_query = state['query']
    evaluation = llm_evaluator.invoke(query_evaluator_prompt.invoke({"user_query": messages,"sql_query": sql_query}))
    return {'query_feedback': evaluation.query_feedback,'query_approved': evaluation.query_approved}

def query_evaluator_router(state: ChatState) -> Literal['Query Optimizer','Query Executor']:
    if state['query_approved'] == 'Yes':
        return 'Query Executor'
    else:
        return 'Query Optimizer'
    
def query_optimizer(state: ChatState) -> ChatState:
    message = state['messages']
    sql_query = state['query']
    query_feedback = state['query_feedback']
    optimized_query = llm_query.invoke(query_optimizer_prompt.invoke({"user_query": message,"sql_query": sql_query,"query_feedback": query_feedback})).query
    return {'query':optimized_query}
    

def query_executor(state: ChatState) -> ChatState:
    query = state['query']
    operation = state['query_operation']
    query_executor_prompt = f"""You are an expert database assistant. You have been given a SQL query to execute on the database.
    Execute the query using the query_executer_tool and return the result. it requires to know the operation type as well.
    Here is the query: {query}
    Here is the operation type: {operation}"""
    response = llm_with_tools.invoke(query_executor_prompt)
    return {'messages':[response], 'tool_called_by':'Query Executor'}

def tool_router(state: ChatState) -> Literal['chatbot','Checker']:
    if state['tool_called_by'] == 'Query Executor' and state['query_operation']=='select':
        return 'Checker'
    else:
        return 'chatbot'

def checker(state: ChatState) -> ChatState:
    booked_times = state['messages'][-1].content
    hours = [int(h) for h in re.findall(r"datetime\.time\(\s*(\d{1,2})", booked_times)]
    check = llm_checker.invoke(booking_slot_checker_prompt.invoke({'booked_times':hours,'user_booking_time':state['booking_time']}))
    return {'available_times':check.available_times,'booking_confirm':check.booking_confirm}

def checker_router(state: ChatState) -> Literal['Booking Confirm','Not Booked']:
    if state['booking_confirm'] == 'yes':
        return 'Booking Confirm'
    else:
        return 'Not Booked'
    
def booking_confirm(state: ChatState) -> ChatState:
    query = llm_query.invoke(insert_query_prompt.invoke({'booker_name':state['booker_name'],'num_persons':state['num_persons'],'booking_date':state['booking_date'],'booking_time':state['booking_time']})).query
    return {'query':query,'query_operation':'insert'}

def not_booked(state: ChatState) -> ChatState:
    prompt = f"""The user's requested booking time is not available. Inform the user about the unavailability and suggest alternative available times. the available times are {state['available_times']}."""
    response = llm.invoke(prompt)
    return {'messages':[response]}
    
def cancelReservation(state: ChatState) -> ChatState:
    pass



graph = StateGraph(ChatState)

graph.add_node('Agent',agent)
graph.add_node('Check Availability',checkAvailability)
graph.add_node('Cancel Reservation',cancelReservation)
graph.add_node('chatbot',chatbot)
graph.add_node('INFO COllector',info_collector)
graph.add_node('INFO Checker',info_checker)
graph.add_node('Query Evaluator',query_evaluator)
graph.add_node('Query Optimizer',query_optimizer)
graph.add_node('Query Executor',query_executor)
graph.add_node('Checker',checker)
graph.add_node('Booking Confirm',booking_confirm)
graph.add_node('Not Booked',not_booked)
graph.add_node('tools',ToolNode(mytools))

graph.add_edge(START, 'Agent')
graph.add_conditional_edges('Agent',router)
graph.add_edge('Check Availability', 'Query Executor')
graph.add_edge('Cancel Reservation','Query Evaluator')
graph.add_edge('INFO COllector','INFO Checker')
graph.add_conditional_edges('chatbot',tools_condition)
graph.add_conditional_edges('tools',tool_router)
graph.add_conditional_edges('Checker',checker_router)
graph.add_edge('Booking Confirm', 'Query Evaluator')
graph.add_conditional_edges('INFO Checker',info_checker_router)
graph.add_conditional_edges('Query Evaluator',query_evaluator_router)
graph.add_conditional_edges('Query Executor',tools_condition)
graph.add_edge('Query Optimizer', 'Query Evaluator')

checkpoint = InMemorySaver()

chatbot = graph.compile(checkpointer=checkpoint)

