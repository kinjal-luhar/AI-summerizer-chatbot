"""
================================================================================
PDF SUMMARIZER CHATBOT - MAIN APPLICATION FILE
================================================================================

ARCHITECTURE OVERVIEW:
This application is a Streamlit-based web interface that allows users to:
1. Upload PDF documents
2. Extract text from PDFs using PyPDF2
3. Generate summaries, answer questions, and extract keywords using LLMs
4. Export results as downloadable PDFs

BACKEND OPTIONS:
- Primary: Replicate API (cloud-hosted Llama 2 models)
- Fallback: Ollama (local LLM inference server)

TECHNOLOGY STACK:
- Streamlit: Web framework for UI
- PyPDF2: PDF text extraction
- Replicate: Cloud LLM API service
- Ollama: Local LLM runtime
- ReportLab: PDF generation for exports

AUTHOR: Kinjal Luhar, Pari Bodana, Hardi Panchal
================================================================================
"""

# ============================================================================
# SECTION 1: IMPORT STATEMENTS
# ============================================================================

# Streamlit: Core web framework - provides UI components, session state, file uploads
import streamlit as st

# Replicate: Cloud API for running LLM models (Llama 2) without local setup
import replicate

# PyPDF2: Library for reading and extracting text from PDF files
import PyPDF2

# os: Operating system interface - used to set environment variables for API tokens
import os

# BytesIO: In-memory binary stream - used to create PDF files in memory before download
from io import BytesIO

# ReportLab: PDF generation library - creates downloadable PDFs from text content
# Gracefully handles case where library is not installed (optional dependency)
try:
    from reportlab.lib.pagesizes import letter  # Standard US letter page size (8.5" x 11")
    from reportlab.pdfgen import canvas  # Canvas object for drawing PDF content
except Exception:
    # If reportlab is not installed, PDF download feature will be disabled
    # This allows the app to run without reportlab, just without download functionality
    letter = None
    canvas = None

# Ollama: Python client for local LLM inference server
# Allows running models locally without cloud API (privacy + cost benefits)
try:
    import ollama  # Local LLM runtime - connects to Ollama server on localhost:11434
except Exception:
    # If ollama package is not installed, local inference will be unavailable
    # App will fall back to Replicate API or show error if both unavailable
    ollama = None

# Configure Streamlit page settings
# Sets the browser tab title that users see
st.set_page_config(page_title="🖊️PDF Summarizer Chatbot")

st.markdown("""
    <style>
        /* Fix file uploader box height so next input doesn't overlap */
        div[data-testid="stFileUploader"] > section {
            margin-bottom: 30px !important;
            padding-bottom: 10px !important;
        }

        /* Fix uploaded file display box */
        div[data-testid="stFileUploader"] [data-testid="stFileUploaderFileName"] {
            display: block !important;
            margin-bottom: 15px !important;
            white-space: normal !important;
        }

        /* Ensure text input stays separated */
        div[data-testid="stTextInput"] {
            margin-top: 35px !important;
            z-index: 10;
            position: relative;
        }

        /* Optional: make upload section scroll smoothly if needed */
        div[data-testid="stFileUploader"] {
            overflow: visible !important;
        }

        /* Add background color to Preview extracted text expander */
        div[data-testid="stExpander"] {
            background-color: var(--background-color) !important;
            border-radius: 8px !important;
            padding: 8px !important;
            margin: 10px 0 !important;
        }

        /* Style the expander header with solid background */
        div[data-testid="stExpander"] > div:first-child {
            background-color: var(--secondary-background-color) !important;
            border: 1px solid rgba(128,128,128,0.25) !important;
            border-radius: 6px !important;
            padding: 12px 16px !important;
            margin-bottom: 8px !important;
        }

        /* Style the expander content with solid background */
        div[data-testid="stExpander"] > div:last-child {
            background-color: var(--background-color) !important;
            border: 1px solid rgba(128,128,128,0.15) !important;
            border-radius: 6px !important;
            padding: 16px !important;
            margin-top: 8px !important;
        }

        /* Force solid background to hide any text behind */
        div[data-testid="stExpander"] {
            background: #1a1a1a !important;
            position: relative !important;
            z-index: 5 !important;
        }

        /* Dark theme background */
        div[data-testid="stExpander"] > div:first-child {
            background: #2a2a2a !important;
        }

        div[data-testid="stExpander"] > div:last-child {
            background: #1a1a1a !important;
        }

        /* Light theme background */
        [data-theme="light"] div[data-testid="stExpander"] {
            background: #ffffff !important;
        }

        [data-theme="light"] div[data-testid="stExpander"] > div:first-child {
            background: #f5f5f5 !important;
        }

        [data-theme="light"] div[data-testid="stExpander"] > div:last-child {
            background: #ffffff !important;
        }

        /* Completely hide keyboard arrow icons from JS */
        .keyboard_arrow_right,
        .keyboard_arrow_down,
        [class*="keyboard_arrow"],
        [class*="arrow_right"],
        [class*="arrow_down"] {
            display: none !important;
            visibility: hidden !important;
            opacity: 0 !important;
        }

        /* Hide all expander icons and arrows */
        div[data-testid="stExpander"] svg,
        div[data-testid="stExpander"] i,
        div[data-testid="stExpander"] .material-icons,
        div[data-testid="stExpander"] [class*="icon"] {
            display: none !important;
            visibility: hidden !important;
        }

        /* Force clean expander header text without icons */
        div[data-testid="stExpander"] .streamlit-expanderHeader {
            display: flex !important;
            align-items: center !important;
            justify-content: flex-start !important;
        }

        div[data-testid="stExpander"] .streamlit-expanderHeader > div:first-child {
            flex: 1 !important;
            margin-right: 0 !important;
        }

        /* Hide any remaining icon elements */
        div[data-testid="stExpander"] *[class*="keyboard"],
        div[data-testid="stExpander"] *[class*="arrow"],
        div[data-testid="stExpander"] *[class*="expand"] {
            display: none !important;
        }

        /* Nuclear option - hide ALL elements that might contain the arrow */
        *[class*="keyboard_arrow_right"],
        *[class*="keyboard_arrow_down"],
        *[class*="arrow_right"],
        *[class*="arrow_down"],
        *[class*="keyboard_arrow"] {
            display: none !important;
            visibility: hidden !important;
            opacity: 0 !important;
            width: 0 !important;
            height: 0 !important;
            font-size: 0 !important;
            line-height: 0 !important;
            overflow: hidden !important;
        }

        /* Target the specific expander toggle icon */
        div[data-testid="stExpander"] button,
        div[data-testid="stExpander"] .streamlit-expanderHeader button,
        div[data-testid="stExpander"] .streamlit-expanderHeader > div:last-child {
            display: none !important;
        }

        /* Force the expander header to show only text */
        div[data-testid="stExpander"] .streamlit-expanderHeader {
            position: relative !important;
        }

        div[data-testid="stExpander"] .streamlit-expanderHeader::after {
            content: "" !important;
            display: none !important;
        }

        /* Hide any pseudo-elements that might contain icons */
        div[data-testid="stExpander"] .streamlit-expanderHeader::before {
            display: none !important;
        }

        /* Target the specific keyboard_arrow_right icon from the HTML structure */
        .st-emotion-cache-19iic4h .st-emotion-cache-1tz5wcb .st-emotion-cache-zkd0x0,
        .st-emotion-cache-19iic4h span[data-testid="stIconMaterial"],
        .st-emotion-cache-19iic4h .ejhh0er0,
        span[data-testid="stIconMaterial"],
        .st-emotion-cache-zkd0x0,
        .ejhh0er0 {
            display: none !important;
            visibility: hidden !important;
            opacity: 0 !important;
            width: 0 !important;
            height: 0 !important;
            font-size: 0 !important;
            line-height: 0 !important;
        }

        /* Hide the entire icon container */
        .st-emotion-cache-19iic4h .st-emotion-cache-1tz5wcb {
            display: none !important;
        }

        /* Ensure only the text div is visible */
        .st-emotion-cache-19iic4h .st-emotion-cache-11fa8fd {
            display: block !important;
            width: 100% !important;
        }
    </style>
""", unsafe_allow_html=True)

def render_header_and_footer():
    # Global UI styling + header and footer
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');

        html, body, [data-testid="stAppViewContainer"] * { font-family: 'Inter', sans-serif; }

        :root { 
            --accent: #7c3aed;
            /* Base colors for custom components (independent of Streamlit theme) */
            --background-color: #0e1117;
            --secondary-background-color: #161b22;
            --text-color: #ffffff;
        }

        /* Hide Streamlit default top header/toolbar so custom header has space */
        header[data-testid="stHeader"], div[data-testid="stToolbar"], div[data-testid="stDecoration"] { display: none !important; }

        /* Center page and add breathing room */
        .block-container { max-width: 900px; padding-top: 110px; padding-bottom: 68px; }

        /* Header pinned to top of viewport */
        .site-header { position: fixed; top: 0; left: 0; right: 0; z-index: 99999; padding: 18px 16px 14px; text-align: center;
            background: rgba(14,17,23,0.96); color: var(--text-color);
            border-bottom: 1px solid rgba(128,128,128,0.25);
            backdrop-filter: blur(10px); }
        .site-spacer { height: 92px; }
        .site-title { display: block; color: var(--text-color) !important; font-weight: 700; font-size: 28px !important; line-height: 1.2; margin: 0 0 2px 0; }
        .site-tagline { font-weight: 400; opacity: .85; margin-top: 4px; font-size: 13px; }
        /* Subtle animated accent under title */
        .site-underline { height: 1px; width: 200px; margin: 10px auto 0; border-radius: 999px;
            background: linear-gradient(90deg, rgba(124,58,237,.0), rgba(124,58,237,.9), rgba(124,58,237,.0));
            box-shadow: 0 0 12px rgba(124,58,237,.35); animation: glow 2.2s ease-in-out infinite alternate; }
        @keyframes glow { from { box-shadow: 0 0 6px rgba(124,58,237,.25);} to { box-shadow: 0 0 14px rgba(124,58,237,.55);} }

        /* Upload card polish */
        [data-testid=stFileUploaderDropzone] { border-radius: 12px; box-shadow: 0 8px 24px rgba(0,0,0,.25);
            background: var(--secondary-background-color); border: 1px solid rgba(128,128,128,0.25); }
        
        /* Add spacing between uploaded file section and input box */
        div[data-testid="stFileUploader"] {
            margin-bottom: 25px !important;
        }

        /* Fix overlap in expander (if affecting layout) */
        div[data-testid="stExpander"] {
            margin-top: 10px !important;
            margin-bottom: 10px !important;
        }

        /* Optional: fix alignment of icon inside expander */
        svg[data-testid="stExpanderToggleIcon"] {
            vertical-align: middle !important;
        }

        /* Buttons */
        .stButton>button { border-radius: 10px; font-weight: 600; border: 1px solid rgba(124,58,237,.35);
            background: var(--accent); color: #fff; transition: transform .08s ease, box-shadow .2s ease, filter .2s ease; }
        .stButton>button:hover { transform: translateY(-1px); box-shadow: 0 8px 18px rgba(124,58,237,.35); filter: brightness(1.05); }
        .stButton>button:active { transform: translateY(0); }

        /* Footer */
        .app-footer { position: sticky; bottom: 0; z-index: 9999; text-align: center; padding: 10px 16px; font-size: 12px;
            background: var(--background-color); color: var(--text-color); border-top: 1px solid rgba(128,128,128,0.25); }
        </style>
        <div class="site-header">
          <h1 class="site-title">PDF Summarizer Chatbot</h1>
          <div class="site-tagline">AI-powered summarizer &amp; QnA assistant</div>
          <div class="site-underline"></div>
        </div>
        <div class="site-spacer"></div>
        """,
        unsafe_allow_html=True,
    )

# Inject header + footer styles
render_header_and_footer()

# ============================================================================
# SECTION 3: PDF TEXT EXTRACTION FUNCTION
# ============================================================================

def extract_text_from_pdf(pdf_file):
    """
    Extract text content from an uploaded PDF file.
    
    PARAMETERS:
        pdf_file: File-like object (Streamlit UploadedFile) containing PDF data
    
    RETURNS:
        str: Concatenated text from all pages of the PDF
    
    HOW IT WORKS:
    1. Creates a PdfReader object to parse the PDF structure
    2. Iterates through all pages in the PDF
    3. Extracts text from each page using extract_text() method
    4. Concatenates all page text into a single string
    
    LIMITATIONS:
    - Only extracts text from text-based PDFs (not scanned images)
    - Does not extract tables, images, or complex layouts
    - Text order may not match visual layout for complex PDFs
    - For scanned PDFs, would need OCR (Optical Character Recognition)
    
    EXAMPLE:
        pdf_text = extract_text_from_pdf(uploaded_file)
        # Returns: "The quick brown fox jumps over the lazy dog..."
    """
    # Create PDF reader object to parse the PDF structure
    # PdfReader reads the PDF file format and provides access to pages
    reader = PyPDF2.PdfReader(pdf_file)
    
    # Initialize empty string to accumulate text from all pages
    text = ""
    
    # Iterate through each page in the PDF
    # reader.pages is a list of Page objects, each containing page content
    for page in reader.pages:
        # Extract text from current page and append to accumulated text
        # extract_text() returns plain text string from the page
        text += page.extract_text()
    
    # Return complete text from entire PDF
    return text


# ============================================================================
# SECTION 4: BACKEND CONFIGURATION (REPLICATE API & OLLAMA)
# ============================================================================

# Sidebar: Configuration panel for backend selection
# This appears on the left side of the Streamlit app
with st.sidebar:
    # Attempt to retrieve Replicate API token from Streamlit secrets
    # Secrets are stored in .streamlit/secrets.toml file
    # This keeps API keys secure and out of source code
    replicate_api = st.secrets.get('REPLICATE_API_TOKEN', '') if hasattr(st, 'secrets') else ''
    
    # If no Replicate token is configured, show local model selection
    # This allows users to choose which local model to use with Ollama
    if 'REPLICATE_API_TOKEN' not in st.secrets:
        # Dropdown menu for selecting local LLM model
        # Models are identified by name:tag format (e.g., "llama3.2:latest")
        local_model_choice = st.selectbox(
            "Local model (Ollama)",
            options=[
                "llama3.2:latest",      # Latest Llama 3.2 model (recommended)
                "llama2:7b-q4_K_M",     # Llama 2 7B, quantized (smaller, faster)
                "llama2:7b",            # Llama 2 7B full precision
                "llama2",                # Default Llama 2 variant
                "mistral:7b",            # Mistral 7B model (alternative to Llama)
                "phi3:mini",            # Microsoft Phi-3 Mini (very small, fast)
                "qwen2.5:7b",            # Qwen 2.5 7B (multilingual support)
                "llama3.1:8b"           # Llama 3.1 8B model
            ],
            index=0,  # Default to first option (llama3.2:latest)
        )
        # Store selected model in session state for use throughout app
        st.session_state["local_model"] = local_model_choice
        
        # If Ollama client is available, provide button to download/verify model
        if ollama is not None:
            if st.button("Pull/verify local model"):
                # Pull model from Ollama repository if not already downloaded
                # This downloads model weights to local machine
                with st.spinner(f"Pulling {local_model_choice}..."):
                    try:
                        # ollama.pull() downloads the model from Ollama's model library
                        # Models are cached locally after first download
                        ollama.pull(local_model_choice)
                        st.success(f"Model ready: {local_model_choice}")
                    except Exception as e:
                        st.error(f"Failed to pull model: {e}")


# ============================================================================
# SECTION 5: API TOKEN VALIDATION
# ============================================================================

# Validate Replicate API token and set environment variable
# Replicate API tokens start with "r8_" and are 40 characters long
token_valid = False

# Check if token exists in Streamlit secrets
if 'REPLICATE_API_TOKEN' in st.secrets:
    token_valid = True
# Also check if token was provided and has correct format
elif replicate_api and replicate_api.startswith('r8_') and len(replicate_api) == 40:
    token_valid = True

# If token is valid, set it as environment variable
# Replicate Python library reads token from environment variable
if token_valid:
    os.environ['REPLICATE_API_TOKEN'] = replicate_api

# Get local model selection from session state
# Defaults to "llama3.2:latest" if not set
# This is used when Replicate API is unavailable
local_model = st.session_state.get("local_model", "llama3.2:latest")


def local_backend_healthcheck():
    """
    Check if local Ollama backend is available and running.
    
    RETURNS:
        tuple: (is_ready: bool, message: str)
            - is_ready: True if Ollama is available and running, False otherwise
            - message: Error message if not ready, empty string if ready
    
    HOW IT WORKS:
    1. Checks if ollama Python package is installed
    2. Attempts to connect to Ollama server (localhost:11434)
    3. Calls ollama.list() to verify server is responding
    4. Returns status and helpful error message if unavailable
    
    WHY IT'S NEEDED:
    - Prevents errors when trying to use local backend that isn't running
    - Provides clear error messages to guide user setup
    - Allows graceful fallback to Replicate API if local backend unavailable
    
    EXAMPLE:
        ready, msg = local_backend_healthcheck()
        if not ready:
            st.error(msg)  # Show error to user
    """
    # Check if ollama Python package is installed
    # If None, the import failed earlier (package not installed)
    if ollama is None:
        return (
            False,
            "Local inference requires the `ollama` Python package. "
            "Install it (https://ollama.com) and make sure the Ollama app is running, "
            "or provide a Replicate API token in `.streamlit/secrets.toml`.",
        )
    
    try:
        # Attempt to connect to local Ollama daemon
        # ollama.list() queries the server for available models
        # This will fail if:
        #   - Ollama server is not running
        #   - Server is not accessible on localhost:11434
        #   - Network/firewall issues
        ollama.list()
    except Exception as exc:
        # Connection failed - server is not running or not accessible
        return (
            False,
            "The local Ollama service is not reachable. Start the Ollama desktop app "
            "or run `ollama serve` in a separate terminal, then retry. "
            f"Details: {exc}",
        )
    
    # Success - Ollama is running and accessible
    return True, ""

# ============================================================================
# SECTION 6: SESSION STATE INITIALIZATION
# ============================================================================

# Initialize chat history structure for conversational context
# messages array stores conversation history: [{"role": "user", "content": "..."}, ...]
# This allows follow-up questions and maintains conversation flow
if "messages" not in st.session_state:
    st.session_state.messages = []

# Store last Q&A response for display and PDF download
# Persists across page reruns so user can see previous answer
if "last_response" not in st.session_state:
    st.session_state["last_response"] = ""

# Store last summary for display and PDF download
# Allows user to download summary even after generating new content
if "last_summary" not in st.session_state:
    st.session_state["last_summary"] = ""

# Store last keywords for display and PDF download
if "last_keywords" not in st.session_state:
    st.session_state["last_keywords"] = ""


def generate_llama2_response(text, question):
    """
    Generate response using Replicate API (cloud-hosted Llama 2 model).
    
    PARAMETERS:
        text: str - PDF text content (will be truncated to 5000 chars)
        question: str - User's question or task prompt
    
    RETURNS:
        Generator/Iterator - Streaming response tokens from the model
    
    HOW IT WORKS:
    1. Constructs prompt with PDF context and user question
    2. Appends chat history for conversational context
    3. Sends prompt to Replicate API
    4. Returns streaming response (tokens generated incrementally)
    
    MODEL DETAILS:
    - Model: a16z-infra/llama13b-v2-chat (13 billion parameter Llama 2)
    - Context Window: 4096 tokens (~16,000 characters)
    - Our limit: 5000 characters (safe margin for prompt overhead)
    
    PARAMETERS EXPLAINED:
    - temperature: 0.1 (low = more deterministic, focused responses)
    - top_p: 0.9 (nucleus sampling - keeps top 90% probability mass)
    - max_length: 2000 (maximum response length in tokens)
    - repetition_penalty: 1.0 (no penalty, can be increased to reduce repetition)
    
    STREAMING:
    Response is streamed (tokens arrive incrementally) for better UX.
    """
    # System message: Instructs model on how to behave
    # Prevents model from role-playing as user or generating multiple responses
    string_dialogue = "You are a helpful assistant. You do not respond as 'User' or pretend to be 'User'. You only respond once as 'Assistant'."
    
    # Construct main prompt with PDF context and question
    # text[:5000] truncates to first 5000 characters to fit context window
    # This is necessary because LLMs have fixed context limits (~4096 tokens)
    prompt = f"Here is the context:\n\n{text[:5000]}\n\nNow answer this question:\n{question}"
    
    # Append chat history for conversational context
    # This allows follow-up questions and maintains conversation flow
    for dict_message in st.session_state.messages:
        if dict_message["role"] == "user":
            # Format user messages
            string_dialogue += "User: " + dict_message["content"] + "\n\n"
        else:
            # Format assistant messages
            string_dialogue += "Assistant: " + dict_message["content"] + "\n\n"
    
    # Call Replicate API to generate response
    # Model ID: a16z-infra/llama13b-v2-chat (13B parameter Llama 2 chat model)
    # Hash: Specific model version for reproducibility
    output = replicate.run(
        'a16z-infra/llama13b-v2-chat:df7690f1994d94e96ad9d568eac121aecf50684a0b0963b25a41cc40061269e5', 
        input={
            "prompt": prompt,              # The full prompt with context and question
            "temperature": 0.1,            # Low temperature = focused, consistent responses
            "top_p": 0.9,                  # Nucleus sampling threshold
            "max_length": 2000,            # Maximum tokens in response
            "repetition_penalty": 1        # No repetition penalty (1.0 = neutral)
        }
    )
    
    # Return streaming response iterator
    # Each iteration yields a chunk of the generated text
    return output


def generate_local_response(text, question, model_name: str = "llama3.2:latest"):
    """
    Generate response using local Ollama server (runs models on your machine).
    
    PARAMETERS:
        text: str - PDF text content (will be truncated to 5000 chars)
        question: str - User's question or task prompt
        model_name: str - Name of Ollama model to use (default: "llama3.2:latest")
    
    RETURNS:
        Generator - Yields response tokens as they're generated (streaming)
    
    HOW IT WORKS:
    1. Constructs prompt with PDF context and user question
    2. Appends chat history for conversational context
    3. Connects to local Ollama server (localhost:11434)
    4. Sends prompt to local model for inference
    5. Yields response tokens incrementally (streaming)
    
    ADVANTAGES OF LOCAL INFERENCE:
    - Privacy: Data never leaves your machine
    - Cost: Free (no API charges)
    - Offline: Works without internet (after model download)
    - Control: Choose model size and configuration
    
    REQUIREMENTS:
    - Ollama desktop app must be running
    - Model must be downloaded: `ollama pull {model_name}`
    - Sufficient RAM/VRAM for model (7B models need ~8GB RAM)
    
    STREAMING:
    Uses generator pattern (yield) to stream tokens as they're generated.
    This provides real-time feedback to users.
    """
    # System message: Instructs model on how to behave
    string_dialogue = "You are a helpful assistant. You do not respond as 'User' or pretend to be 'User'. You only respond once as 'Assistant'."
    
    # Construct main prompt with PDF context and question
    # Truncate to 5000 characters to fit within model's context window
    prompt = f"Here is the context:\n\n{text[:5000]}\n\nNow answer this question:\n{question}"
    
    # Append chat history for conversational context
    for dict_message in st.session_state.messages:
        if dict_message["role"] == "user":
            string_dialogue += "User: " + dict_message["content"] + "\n\n"
        else:
            string_dialogue += "Assistant: " + dict_message["content"] + "\n\n"
    
    # Verify Ollama client is installed
    if ollama is None:
        raise RuntimeError("Ollama client not installed")
    
    try:
        # Call Ollama API to generate response
        # stream=True enables streaming (tokens arrive incrementally)
        # Model must be pulled first: ollama pull {model_name}
        stream = ollama.generate(model=model_name, prompt=prompt, stream=True)
    except Exception as e:
        # Connection failed - provide helpful error message
        raise RuntimeError(
            "Unable to connect to the local Ollama service. Make sure the Ollama desktop app "
            "is running (or run `ollama serve`) and that the model is pulled via "
            f"`ollama pull {model_name}`. Details: {e}"
        )
    
    # Yield each chunk of response as it's generated
    # This creates a generator that streams tokens to the caller
    for chunk in stream:
        # Extract response text from chunk dictionary
        # chunk.get("response", "") safely gets response or empty string
        yield chunk.get("response", "")


def get_model_response(context_text: str, prompt_text: str):
    """
    Unified function to get LLM response with automatic fallback.
    
    PARAMETERS:
        context_text: str - PDF text content (context for the model)
        prompt_text: str - User's question or task instruction
    
    RETURNS:
        Generator/Iterator - Streaming response from the model
    
    FALLBACK STRATEGY:
    1. Primary: Try Replicate API (if token is valid)
    2. Fallback: Use local Ollama (if Replicate fails or unavailable)
    3. Error: Raise exception if both backends unavailable
    
    WHY THIS APPROACH:
    - Provides redundancy (if one backend fails, try the other)
    - Allows users without Replicate token to use local models
    - Gives clear error messages when no backend is available
    - Ensures app always tries best available option
    
    ERROR HANDLING:
    - Catches Replicate API errors and attempts local fallback
    - Provides actionable error messages with setup instructions
    - Prevents silent failures
    """
    # Track if Replicate API call failed (for better error messages)
    remote_error = None
    
    # Try Replicate API first (if token is configured)
    if token_valid:
        try:
            # Call Replicate API - returns streaming response
            return generate_llama2_response(context_text, prompt_text)
        except Exception as exc:
            # Replicate API failed - save error for fallback message
            remote_error = exc

    # Replicate unavailable or failed - check local backend
    ready, message = local_backend_healthcheck()
    
    if not ready:
        # Local backend is also unavailable
        if remote_error:
            # Both backends failed - provide comprehensive error
            raise RuntimeError(
                f"Replicate backend failed ({remote_error}). Local fallback is unavailable: {message}"
            )
        # Only local backend unavailable (no Replicate token)
        raise RuntimeError(message)

    # Local backend is ready - use it as fallback
    return generate_local_response(context_text, prompt_text, model_name=local_model)


def build_pdf(title: str, sections):
    """
    Build a formatted PDF document in memory from text content.
    
    PARAMETERS:
        title: str - Main title for the PDF document
        sections: list of tuples - Each tuple is (heading: str, body_text: str)
            Example: [("Question", "What is AI?"), ("Answer", "AI is...")]
    
    RETURNS:
        bytes - PDF file as binary data, or None if reportlab is unavailable
    
    HOW IT WORKS:
    1. Creates in-memory buffer (BytesIO) to hold PDF data
    2. Creates ReportLab Canvas object for drawing PDF content
    3. Draws title at top of first page
    4. For each section:
       - Draws heading in bold
       - Wraps body text to fit page width
       - Handles page breaks automatically
    5. Saves PDF to buffer and returns as bytes
    
    PAGE LAYOUT:
    - Page size: US Letter (8.5" x 11")
    - Margins: 50 points on all sides
    - Font: Helvetica (Bold for headings, Regular for body)
    - Line spacing: 14 points between lines
    
    WORD WRAPPING:
    - Splits text into words
    - Measures text width to fit within margins
    - Breaks lines when text exceeds page width
    - Handles multi-line paragraphs
    
    USAGE:
        pdf_bytes = build_pdf("My Document", [("Section 1", "Content here")])
        # pdf_bytes can be downloaded or saved to file
    """
    # Check if ReportLab is available
    # If not installed, return None (download feature disabled)
    if canvas is None or letter is None:
        return None

    # Create in-memory buffer to hold PDF data
    # BytesIO allows creating file-like object in RAM (no disk I/O)
    buffer = BytesIO()
    
    # Create PDF canvas with US Letter page size
    # Canvas is the drawing surface for PDF content
    c = canvas.Canvas(buffer, pagesize=letter)
    
    # Get page dimensions (width, height in points)
    # 1 point = 1/72 inch
    width, height = letter

    # Set margins (50 points = ~0.7 inches)
    margin = 50
    
    # Start drawing from top of page (accounting for margin)
    # y coordinate decreases as we move down the page
    y = height - margin

    # Draw main title at top of page
    c.setFont("Helvetica-Bold", 16)  # Bold, 16pt font
    c.drawString(margin, y, title)   # Draw title at (margin, y)
    y -= 30  # Move down 30 points for next content

    # Set default font for body text
    c.setFont("Helvetica", 11)  # Regular, 11pt font

    # Process each section (heading + body text)
    for heading, body in sections:
        # Skip empty sections
        if not body:
            continue

        # Add section heading
        # Check if we need a new page (not enough space for heading + some text)
        if y < margin + 40:
            c.showPage()  # Create new page
            y = height - margin  # Reset to top of new page
            c.setFont("Helvetica", 11)  # Reset font
        
        # Draw heading in bold
        c.setFont("Helvetica-Bold", 12)  # Bold, 12pt for headings
        c.drawString(margin, y, heading)  # Draw heading
        y -= 18  # Move down for body text

        # Add body text with word wrapping
        c.setFont("Helvetica", 11)  # Regular font for body
        max_width = width - 2 * margin  # Maximum text width (page width minus margins)
        
        # Process each line in body (split by newlines)
        for line in body.split("\n"):
            words = line.split()  # Split line into words
            current = ""  # Current line being built
            
            # Build lines word by word
            for w in words:
                # Test if adding this word would exceed page width
                test = (current + " " + w).strip()
                if c.stringWidth(test, "Helvetica", 11) <= max_width:
                    # Word fits - add it to current line
                    current = test
                else:
                    # Word doesn't fit - draw current line and start new line
                    # Check if we need a new page
                    if y < margin + 20:
                        c.showPage()  # New page
                        y = height - margin
                        c.setFont("Helvetica", 11)
                    # Draw the completed line
                    c.drawString(margin, y, current)
                    y -= 14  # Move down one line (14pt line spacing)
                    current = w  # Start new line with current word
            
            # Draw remaining text if any
            if current:
                # Check if we need a new page
                if y < margin + 20:
                    c.showPage()
                    y = height - margin
                    c.setFont("Helvetica", 11)
                # Draw the line
                c.drawString(margin, y, current)
                y -= 14  # Move down for next line
        
        # Add spacing after section
        y -= 10

    # Finalize PDF
    c.showPage()  # Ensure we have a complete page
    c.save()  # Save PDF to buffer
    
    # Reset buffer position to beginning
    buffer.seek(0)
    
    # Return PDF as bytes (ready for download)
    return buffer.getvalue()


# ============================================================================
# SECTION 7: MAIN USER INTERFACE
# ============================================================================

# Caption: Instructions for user
st.caption("Upload a PDF and choose an action below")

# Small highlight strip explaining the three main features (UI enhancement)
st.markdown(
    """
    <div style="
        margin-top: 4px;
        margin-bottom: 10px;
        padding: 10px 14px;
        border-radius: 10px;
        background: linear-gradient(90deg, rgba(124,58,237,0.16), rgba(56,189,248,0.08));
        border: 1px solid rgba(148,163,184,0.45);
        font-size: 13px;
    ">
      <strong style="color:#e5e7eb;">Tips:</strong>
      <span style="color:#cbd5f5;">Use <strong>Q&amp;A</strong> for specific questions, <strong>Summarize</strong> for quick overviews, and <strong>Keywords</strong> to spot the main topics.</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# Backend availability check
# If no Replicate token, verify local Ollama backend is running
# This prevents errors when user tries to use features without backend
local_ready = True
local_ready_message = ""
if not token_valid:
    # Check if local backend is available
    local_ready, local_ready_message = local_backend_healthcheck()
    if not local_ready:
        # Neither backend is available - show error and stop app
        st.error(
            "No Replicate API token found and the local Ollama backend is unavailable.\n\n"
            f"{local_ready_message}"
        )
        st.stop()  # Stop execution - user must fix backend issue

# PDF File Upload Component
# Allows user to upload PDF files from their computer
# type="pdf" restricts uploads to PDF files only
uploaded_file = st.file_uploader("Upload a PDF file", type="pdf")

# Initialize PDF text variable
pdf_text = ""

# Process uploaded PDF if file is provided
if uploaded_file:
    # Extract text from PDF (shows spinner during processing)
    with st.spinner("Extracting text from PDF..."):
        # Call extraction function to get text from all pages
        pdf_text = extract_text_from_pdf(uploaded_file)
    
    # Preview expander: Shows first 2000 characters of extracted text
    # Allows user to verify PDF was processed correctly
    with st.expander("Preview extracted text"):
        st.text((pdf_text or "")[:2000])  # Show first 2000 chars

# Create three tabs for different features
# Tabs organize functionality: Q&A, Summarization, Keyword Extraction
tab_qa, tab_sum, tab_keys = st.tabs(["Q&A", "Summarize", "Keywords"])

# ============================================================================
# TAB 1: Q&A (Question & Answer)
# ============================================================================
# Allows users to ask questions about the PDF content and get AI-generated answers

with tab_qa:
    # Text area for user to enter their question
    # height=120 provides enough space for multi-line questions
    question = st.text_area(
        "Your question", 
        placeholder="Ask anything about the uploaded PDF...", 
        height=120
    )
    
    # Two-column layout for buttons (side by side)
    col1, col2 = st.columns([1,1])  # Equal width columns
    
    with col1:
        # Ask button: Triggers question processing
        ask = st.button("Ask", use_container_width=True)
    
    with col2:
        # Clear button: Resets chat history and last response
        clear = st.button("Clear", use_container_width=True)
    
    # Handle Clear button click
    if clear:
        # Reset last response and chat history
        # This allows user to start fresh conversation
        st.session_state["last_response"] = ""
        st.session_state["messages"] = []
    
    # Handle Ask button click
    if ask:
        # Validation: Check if PDF is uploaded
        if not uploaded_file:
            st.warning("Please upload a PDF first.")
        # Validation: Check if question is not empty
        elif not question.strip():
            st.warning("Please enter a question.")
        else:
            # Process the question with LLM
            with st.spinner("Thinking..."):
                try:
                    # Get response from LLM (Replicate or Ollama)
                    response = get_model_response(pdf_text, question)

                    # Build full response string from streamed chunks
                    full_response = ""
                    for item in response:
                        full_response += item

                    # Store response in session state for persistence
                    st.session_state["last_response"] = full_response

                    # Add to chat history for conversational context
                    # This allows follow-up questions to reference previous conversation
                    st.session_state["messages"].append({"role": "user", "content": question})
                    st.session_state["messages"].append({"role": "assistant", "content": full_response})

                except Exception as e:
                    # Handle errors gracefully (network issues, model errors, etc.)
                    st.error(f"Model error: {e}")
    
    # Display last response if available
    # This persists across page reruns so user can see previous answer
    if st.session_state.get("last_response"):
        st.subheader("Answer")
        st.markdown(st.session_state["last_response"])

        # PDF Download Feature for Q&A
        # Check if ReportLab is available for PDF generation
        if canvas is None:
            # ReportLab not installed - show info message
            st.info("Install `reportlab` to enable PDF downloads (e.g. `pip install reportlab`).")
        else:
            # Generate PDF with question and answer
            qa_pdf = build_pdf(
                "PDF Q&A",  # PDF title
                [
                    ("Question", question or ""),  # Question section
                    ("Answer", st.session_state.get("last_response", "")),  # Answer section
                ],
            )
            
            # If PDF was generated successfully, show download button
            if qa_pdf:
                st.download_button(
                    "Download Q&A as PDF",
                    data=qa_pdf,  # PDF bytes data
                    file_name="pdf_qa.pdf",  # Suggested filename
                    mime="application/pdf",  # MIME type for browser
                    use_container_width=True,  # Full width button
                )

# ============================================================================
# TAB 2: SUMMARIZE
# ============================================================================
# Generates concise bullet-point summaries of PDF content

with tab_sum:
    # Slider to control summary length (number of bullet points)
    # Range: 3-15 points, default: 7 points
    # User can adjust based on desired detail level
    length = st.slider("Summary length (approximate)", 3, 15, 7)
    
    # Button to trigger summarization
    do_sum = st.button("Summarize", use_container_width=True)
    
    # Handle Summarize button click
    if do_sum:
        # Validation: Check if PDF is uploaded
        if not uploaded_file:
            st.warning("Please upload a PDF first.")
        else:
            # Construct summarization prompt
            # Instructs model to create bullet-point summary of specified length
            # Truncates PDF text to 5000 chars to fit context window
            prompt = f"Summarize the document in about {length} bullet points. Be concise and objective.\n\nContext:\n\n{pdf_text[:5000]}"
            
            # Process summarization with LLM
            with st.spinner("Summarizing..."):
                try:
                    # Get summary from LLM (streamed chunks)
                    response = get_model_response(pdf_text, prompt)

                    # Build full summary string from streamed chunks
                    full = ""
                    for item in response:
                        full += item

                    # Store summary in session state for persistence and download
                    st.session_state["last_summary"] = full

                except Exception as e:
                    # Handle errors
                    st.error(f"Model error: {e}")

    # Display last summary if available
    if st.session_state.get("last_summary"):
        st.subheader("Summary")
        st.markdown(st.session_state["last_summary"])

        # PDF Download Feature for Summary
        if canvas is None:
            st.info("Install `reportlab` to enable PDF downloads (e.g. `pip install reportlab`).")
        else:
            # Generate PDF with summary content
            sum_pdf = build_pdf(
                "PDF Summary",  # PDF title
                [
                    ("Summary", st.session_state.get("last_summary", "")),  # Summary section
                ],
            )
            
            # Show download button if PDF generated successfully
            if sum_pdf:
                st.download_button(
                    "Download Summary as PDF",
                    data=sum_pdf,
                    file_name="pdf_summary.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )

# ============================================================================
# TAB 3: KEYWORDS
# ============================================================================
# Extracts key terms and phrases from PDF content

with tab_keys:
    # Slider to control number of keywords to extract
    # Range: 3-20 keywords, default: 8 keywords
    # User can adjust based on desired detail level
    k = st.slider("Number of keywords", 3, 20, 8)
    
    # Button to trigger keyword extraction
    do_kw = st.button("Extract keywords", use_container_width=True)
    
    # Handle Extract Keywords button click
    if do_kw:
        # Validation: Check if PDF is uploaded
        if not uploaded_file:
            st.warning("Please upload a PDF first.")
        else:
            # Construct keyword extraction prompt
            # Instructs model to extract specified number of keywords/phrases
            # Requests comma-separated list format for easy parsing
            # Truncates PDF text to 5000 chars to fit context window
            prompt = f"Extract the top {k} keywords or key phrases from the following context.\nReturn a simple comma-separated list only.\n\nContext:\n{pdf_text[:5000]}"
            
            # Process keyword extraction with LLM
            with st.spinner("Extracting..."):
                try:
                    # Get keywords from LLM (streamed chunks)
                    response = get_model_response(pdf_text, prompt)

                    # Build full keyword string from streamed chunks
                    full = ""
                    for item in response:
                        full += item

                    # Store keywords in session state for persistence and download
                    st.session_state["last_keywords"] = full

                except Exception as e:
                    # Handle errors
                    st.error(f"Model error: {e}")

    # Display last keywords if available
    if st.session_state.get("last_keywords"):
        st.subheader("Keywords")
        st.markdown(st.session_state["last_keywords"])

        # PDF Download Feature for Keywords
        if canvas is None:
            st.info("Install `reportlab` to enable PDF downloads (e.g. `pip install reportlab`).")
        else:
            # Generate PDF with keywords content
            kw_pdf = build_pdf(
                "PDF Keywords",  # PDF title
                [
                    ("Keywords", st.session_state.get("last_keywords", "")),  # Keywords section
                ],
            )
            
            # Show download button if PDF generated successfully
            if kw_pdf:
                st.download_button(
                    "Download Keywords as PDF",
                    data=kw_pdf,
                    file_name="pdf_keywords.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )

# ============================================================================
# FOOTER
# ============================================================================

# Add footer at the end of page so it appears at the bottom (single instance)
# Footer is sticky (stays at bottom when scrolling) and shows developer credits
st.markdown(
    """
    <div class="app-footer">Developed with ❤️ by Kinjal Luhar, Pari Bodana &amp; Hardi Panchal</div>
    """,
    unsafe_allow_html=True,
)
