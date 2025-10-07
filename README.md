# 🤖 AI Restaurant Booking System

This project, an **AI-Powered Restaurant Management and Booking System**, provides a seamless, conversational way for customers to make reservations and check restaurant information. Instead of relying on traditional web forms or human staff, the system uses an intelligent AI agent hosted on a **Streamlit chatbot interface** to handle the entire booking process from inquiry to confirmation.

***

## ✨ Features

### 1. Conversational Booking via Streamlit

* **Natural Language Interaction:** Customers interact with the restaurant using a simple chat interface within the Streamlit web application.
* **Intelligent Information Gathering:** The AI agent is designed to manage multi-turn conversations, accurately extracting all required booking attributes: **Booker Name, Booking Date, Booking Time, and Number of Persons.**
* **General Inquiry Handling:** Answers general questions about the restaurant (menu, capacity, services) using a centralized knowledge base.

### 2. Real-Time Availability & Scheduling

* **Dynamic Slot Calculation:** The system checks the database for existing bookings on the requested date.
* **Optimized Time Window:** The AI calculates and presents only the **available time slots** between 10:00 AM and 10:00 PM, excluding already booked times.
* **Booking Confirmation:** If the customer's requested time is available (or they select an available alternative), the agent executes a database transaction to confirm the reservation instantly.

### 3. Management & Database

* **Centralized Database:** All booking data is stored and managed in a persistent database (e.g., SQLite/PostgreSQL).
* **Schedule View:** A simple interface or section for the restaurant owner to view the daily/weekly schedule of confirmed reservations.
* **Booking History:** Maintains a complete log of all successful and pending reservations.

***

## 🛠️ Technology Stack

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| **AI/Orchestration** | LangChain, LangGraph, Google Gemini | Handles state, intent recognition, conversational flow, and business logic. |
| **User Interface** | Streamlit | The front-end application used by customers for the chat interface. |
| **Backend Logic** | Python (Flask/FastAPI) | Runs the AI agent pipeline and connects to the database. |
| **Database** | SQLite (for development) / PostgreSQL | Stores booking records and restaurant configuration data. |

***

## 🚀 Setup and Installation

### Prerequisites

* Python (3.9+)
* An API key for Google Gemini (`GEMINI_API_KEY`)

### Installation Steps

1.  **Clone the repository:**
    ```bash
    git clone [Your-Repo-Link] restaurant-booking-ai
    cd restaurant-booking-ai
    ```
2.  **Set up the virtual environment and install dependencies:**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows use `venv\Scripts\activate`
    pip install -r requirements.txt # (Ensure this includes streamlit, langchain, etc.)
    ```
3.  **Configure environment variables:**
    Create a `.env` file in your root directory with your key:
    ```
    GEMINI_API_KEY="YOUR_API_KEY_HERE"
    ```
4.  **Run the Streamlit Application:**
    Launch the Streamlit app which hosts the chatbot:
    ```bash
    streamlit run app.py # Replace app.py with your main streamlit file name
    ```
5.  **Access:** Open the local URL displayed in your terminal (usually `http://localhost:8501`) to start interacting with the booking agent.

***
