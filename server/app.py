from flask import Flask, request
from flask_cors import CORS, cross_origin
import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from langchain_community.document_loaders import TextLoader 
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from dotenv import load_dotenv
import urllib.parse
import threading
import time
# For errors regarding debugging
import langchain
langchain.debug = os.getenv("LANGCHAIN_DEBUG", "false").lower() == "true"


load_dotenv()

app = Flask(__name__)
CORS(app)

@app.route("/init")
@cross_origin()
def init():
    #Accepts a URL parameter from the client.
    #Performs website scraping in a separate thread for better responsiveness.
    #Handles timeouts if the scraping takes too long.

    url = request.args.get('url')  #This line retrieves the value of a query parameter named url from the incoming request.
    if url is None:
        return "Error: Missing 'url' parameter", 400
    domain_name = extract_domain_name(url)  #This line  extracts the domain name from the provided URL and stores it in the domain_name variable.
    print(domain_name)
    output_file = f"scrapedData.txt"
    open(output_file, 'w').close()  # This creates an empty file if it doesn't exist or clears its contents if it already exists.
    def scrape_in_thread():
        scrape_website(url, output_file, domain_name)
    thread = threading.Thread(target=scrape_in_thread)   #creates a new thread
    thread.start()   # starts a thread
    thread.join(timeout=10)
    if thread.is_alive():
        return {"Response":"Scraping timed out after 2 minutes"}, 200
    return {"Response":"Scraping timed out after 2 minutes"}, 200

def answer_query(user_query):
    #Similarity Search: It retrieves relevant passages from a database based on how similar they are to the user query (using FAISS and embeddings).
    '''Similarity Search: It retrieves relevant passages from a database based on how similar they are to the user query (using FAISS and embeddings).
    Contextual LLM: It leverages a large language model (ChatGoogleGenerativeAI) to answer the question in a conversational style, 
    considering the retrieved context (passages) and the user query.'''

    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L12-v2")   #This model likely generates vector embeddings for text data.
    db = FAISS.load_local("database", embeddings,allow_dangerous_deserialization=True)
    docs = db.similarity_search(user_query)
    qa_prompt = "Use the following pieces of context to answer the user's question. If you don't know the answer, just say that you don't know, don't try to make up an answer.----------------"
    content = "\n".join([x.page_content for x in docs[:3]])
    input_text = qa_prompt + "\nContext:" + content + "\nUser question:\n" + user_query
    llm = ChatGoogleGenerativeAI(model="gemini-pro")
    return llm.invoke(input_text).content

@app.route("/ask", methods=["POST"])
@cross_origin()
def answer():
    '''Accepts a user query as JSON data in a POST request.
    Validates the presence of the query parameter in the request body.
    Calls the answer_query function to generate an answer using the LLM and retrieved context.
    Returns the answer as JSON data in the response.
    Handles requests with invalid methods (e.g., GET) appropriately.
    '''
    if request.method == "POST":
        user_query = request.json.get('query')
        if user_query is None:
            return "Error: Missing 'query' in request body", 400
        answer = answer_query(user_query)
        return {"answer":answer}, 200
    else:
        return "405 Method Not Allowed", 405

@app.route("/chat")
@cross_origin()
def chat():
    user_query = request.args.get('query')
    if user_query is None:
        return "Error: Missing 'query' in request body", 400
    answer = answer_query(user_query)
    return answer, 200

@app.route("/create")
#It loads scraped website content from a text file.
#It splits the large chunks of text into smaller, more manageable pieces.
#It generates vector embeddings for each text chunk using a pre-trained model.
#It builds a FAISS index from the text chunks and their corresponding embeddings.
#It saves the FAISS index for future use.
@cross_origin()
def create():
    loader = TextLoader("./scrapedData.txt")
    pages = loader.load()
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L12-v2")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size = 1200,
        chunk_overlap = 200,
        length_function = len,
    )
    docs_chunks = text_splitter.split_documents(pages)
    db = FAISS.from_documents(docs_chunks, embeddings)
    db.save_local("database")
    return {"response":"Success"}, 200



def scrape_website(url, output_file, domain_name, visited_urls=None):
    # A fresh set per scrape: a default of set() would be shared across requests,
    # so scraping the same site a second time would find nothing
    if visited_urls is None:
        visited_urls = set()
    # Check if URL has already been visited to avoid infinite loops
    if url in visited_urls:
        return
    visited_urls.add(url)
    
    try:
        response = requests.get(url)  # retrieve url
        if response.status_code == 200:
            print(url)
            soup = BeautifulSoup(response.content, 'html.parser')  #This line parses the HTML content of the response using the BeautifulSoup library.  
             #It creates a BeautifulSoup object (soup) that can be used to navigate and extract data from the HTML structure.
            linked_page_data = scrape_data_from_page(soup)
            # Write scraped data to a text file
            with open(output_file, 'a', encoding='utf-8') as file:
                file.write(str(linked_page_data))   #This line writes the extracted data (linked_page_data) converted to a string format into the output file.
            # Recursively follow links on the page
            for link in soup.find_all('a', href=True):
                next_url = urljoin(url, link['href'])
                # Check if the URL contains "etlab"
                if domain_name in next_url:
                    scrape_website(next_url, output_file, domain_name, visited_urls)
    except Exception as e:
        print("Error occurred while scraping", url)
        print(e)


def scrape_data_from_page(soup):
    # Initialize an empty string to store the formatted data
    formatted_data = ''

    # Find all <p> tags in the soup
    paragraphs = soup.find_all('p')

    # Iterate over each <p> tag
    for p in paragraphs:
        # Extract the text from the <p> tag and strip leading/trailing whitespace
        paragraph_text = p.text.strip()
        # Check if the paragraph is not empty
        if paragraph_text:
            # Append the formatted paragraph text to the string with a newline character
            formatted_data += paragraph_text + "\n "

    # Return the formatted data
    return formatted_data

def extract_domain_name(link):
    parsed_url = urllib.parse.urlparse(link)
    netloc = parsed_url.netloc
    domain_parts = netloc.split(".")
    if len(domain_parts) >= 2:
        if(domain_parts[0]!="www"):
            return domain_parts[0] 
        return domain_parts[1] 
    else:
        return None


if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    port = int(os.getenv("PORT", "5000"))
    app.run(debug=debug, port=port)