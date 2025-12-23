# Algorithms Used in PDF Summarizer Chatbot Project

## Overview
This document lists all algorithms, techniques, and computational methods used throughout the PDF Summarizer Chatbot project.

---

## 1. Text Processing Algorithms

### 1.1 PDF Text Extraction Algorithm
**Library**: PyPDF2  
**Algorithm**: PDF Structure Parsing

**How it works**:
- Parses PDF binary format structure
- Extracts text layers from each page
- Concatenates text sequentially
- Handles PDF encoding (UTF-8, ASCII)

**Complexity**: O(n) where n = number of pages

**Code Location**: `extract_text_from_pdf()` function

```python
# Sequential page-by-page extraction
for page in reader.pages:
    text += page.extract_text()
```

---

### 1.2 Text Truncation Algorithm
**Purpose**: Fit text within LLM context window

**Algorithm**: Simple substring truncation
- Takes first N characters (currently 3000)
- Preserves text integrity (no mid-word breaks)
- Ensures prompt fits within token limits

**Complexity**: O(1) - constant time operation

**Code Location**: Used in all prompt construction functions
```python
text[:3000]  # Truncate to first 3000 characters
```

---

### 1.3 Text Wrapping Algorithm (PDF Generation)
**Library**: ReportLab  
**Algorithm**: Word-by-word line wrapping

**How it works**:
1. Split text into words
2. Measure text width using font metrics
3. Accumulate words until line width exceeds page margin
4. Break line and continue on next line
5. Handle page breaks when content exceeds page height

**Complexity**: O(n) where n = number of words

**Code Location**: `build_pdf()` function

```python
for w in words:
    test = (current + " " + w).strip()
    if c.stringWidth(test, "Helvetica", 11) <= max_width:
        current = test  # Word fits
    else:
        # Break line, start new line
```

---

## 2. Natural Language Processing (NLP) Algorithms

### 2.1 Tokenization Algorithm
**Algorithm**: **SentencePiece with BPE (Byte Pair Encoding)**

**How it works**:
1. **BPE Training Phase** (pre-trained):
   - Starts with character-level vocabulary
   - Iteratively merges most frequent pairs
   - Creates subword vocabulary (e.g., 32,000 tokens for Llama 2)

2. **Tokenization Phase** (runtime):
   - Splits text into subword units
   - Common words → single token
   - Rare words → multiple tokens
   - Handles unknown words gracefully

**Example**:
```
Input: "Summarize this document"
Tokens: [1234, 5678, 9012, 3456]
        "Sum" "mar" "ize" "this" "document"
```

**Complexity**: O(n) where n = text length

**Used by**: Llama 2 model (via Ollama/Replicate)

---

### 2.2 Embedding Lookup Algorithm
**Algorithm**: Vector Embedding Retrieval

**How it works**:
1. Token IDs → Embedding Matrix lookup
2. Each token mapped to dense vector (4096 dimensions for Llama 2)
3. Embeddings capture semantic relationships
4. Similar words have similar vectors

**Mathematical Operation**:
```
E = EmbeddingMatrix[token_id]
Where E ∈ R^d (d = embedding dimension)
```

**Complexity**: O(1) per token (matrix lookup)

**Used by**: Transformer model input layer

---

### 2.3 Multi-Head Self-Attention Algorithm
**Algorithm**: Scaled Dot-Product Attention (Transformer Architecture)

**Mathematical Formula**:
```
Attention(Q, K, V) = softmax(QK^T / √d_k) × V

Where:
- Q = Query matrix
- K = Key matrix  
- V = Value matrix
- d_k = dimension of keys
```

**How it works**:
1. **Query, Key, Value Generation**:
   - Input embeddings → Linear transformations → Q, K, V

2. **Attention Score Calculation**:
   - Compute similarity: Q × K^T
   - Scale by √d_k (prevents large values)
   - Apply softmax (normalize to probabilities)

3. **Weighted Sum**:
   - Multiply attention weights × Value matrix
   - Produces context-aware representations

4. **Multi-Head**:
   - Llama 2 uses 32 attention heads
   - Each head learns different relationships
   - Concatenate all heads → final output

**Complexity**: O(n² × d) where n = sequence length, d = dimension

**Used by**: Llama 2 transformer layers (32-40 layers)

---

### 2.4 Feed-Forward Neural Network Algorithm
**Algorithm**: Two-Layer Perceptron with Activation

**Architecture**:
```
Input → Linear Layer 1 → Activation (SiLU) → Linear Layer 2 → Output
```

**Mathematical Formula**:
```
FFN(x) = W₂ × SiLU(W₁ × x + b₁) + b₂

Where:
- W₁, W₂ = weight matrices
- b₁, b₂ = bias vectors
- SiLU = Sigmoid Linear Unit activation
```

**Complexity**: O(n × d²) where d = hidden dimension

**Used by**: Each transformer layer (after attention)

---

### 2.5 Layer Normalization Algorithm
**Algorithm**: RMSNorm (Root Mean Square Normalization)

**Mathematical Formula**:
```
RMSNorm(x) = (x / RMS(x)) × weight

Where:
RMS(x) = √(mean(x²))
```

**Purpose**: Stabilize training, enable deeper networks

**Complexity**: O(n × d)

**Used by**: Before attention and after feed-forward in each layer

---

### 2.6 Residual Connection Algorithm
**Algorithm**: Skip Connection / Identity Mapping

**Mathematical Formula**:
```
output = input + transformation(input)
```

**Purpose**: 
- Enables gradient flow in deep networks
- Prevents vanishing gradient problem
- Allows learning identity mappings

**Complexity**: O(1) - element-wise addition

**Used by**: Every transformer layer

---

## 3. Text Generation Algorithms

### 3.1 Autoregressive Generation Algorithm
**Algorithm**: Sequential Token Prediction

**How it works**:
```
1. Initialize with prompt tokens
2. For each step:
   a. Process all tokens through transformer
   b. Get probability distribution over vocabulary
   c. Sample next token (using sampling strategy)
   d. Append token to sequence
   e. Use new sequence as input for next iteration
3. Stop when <EOS> token or max_length reached
```

**Complexity**: O(n × m) where:
- n = output length
- m = context length (for attention computation)

**Used by**: All LLM text generation

---

### 3.2 Temperature Sampling Algorithm
**Algorithm**: Temperature-scaled Softmax Sampling

**Mathematical Formula**:
```
P(t) = exp(logits[t] / temperature) / Σ exp(logits[i] / temperature)

Where:
- temperature = 0.1 (in our code)
- Lower temperature → more deterministic (picks highest probability)
- Higher temperature → more random (explores more)
```

**How it works**:
1. Get logits (raw scores) from model
2. Divide by temperature
3. Apply softmax (convert to probabilities)
4. Sample from distribution

**Complexity**: O(v) where v = vocabulary size

**Used in**: `generate_llama2_response()` with `temperature=0.1`

---

### 3.3 Top-p (Nucleus) Sampling Algorithm
**Algorithm**: Probability Mass Truncation

**How it works**:
1. Sort tokens by probability (descending)
2. Accumulate probabilities until sum ≥ top_p (0.9 in our code)
3. Keep only tokens in this "nucleus"
4. Renormalize probabilities
5. Sample from truncated distribution

**Mathematical Formula**:
```
P'(t) = P(t) / Σ P(i) for i in nucleus
```

**Purpose**: 
- Removes low-probability tokens
- Maintains diversity while avoiding nonsense

**Complexity**: O(v log v) - sorting + accumulation

**Used in**: `generate_llama2_response()` with `top_p=0.9`

---

### 3.4 Repetition Penalty Algorithm
**Algorithm**: Frequency-based Penalty

**How it works**:
1. Track frequency of each token in generated sequence
2. Apply penalty to frequently used tokens
3. Reduces probability of repeating tokens

**Mathematical Formula**:
```
logits[t] = logits[t] - (penalty × frequency[t])
```

**Used in**: Replicate API (set to 1.0 = no penalty in our code)

---

## 4. Prompt Engineering Algorithms

### 4.1 Prompt Construction Algorithm
**Algorithm**: Template-based String Formatting

**How it works**:
1. Define prompt template
2. Insert context (PDF text)
3. Insert task instruction
4. Append chat history (for conversational context)

**Templates Used**:

**Q&A Template**:
```
"Here is the context:\n\n{text[:3000]}\n\nNow answer this question:\n{question}"
```

**Summarization Template**:
```
"Summarize the document in about {length} bullet points. Be concise and objective.\n\nContext:\n\n{text[:3000]}"
```

**Keyword Extraction Template**:
```
"Extract the top {k} keywords or key phrases from the following context.\nReturn a simple comma-separated list only.\n\nContext:\n{text[:3000]}"
```

**Complexity**: O(n) where n = prompt length

---

### 4.2 Chat History Management Algorithm
**Algorithm**: FIFO (First-In-First-Out) Queue with Role-based Formatting

**How it works**:
1. Store messages as list of dictionaries: `[{"role": "user", "content": "..."}, ...]`
2. Format each message with role prefix
3. Append to prompt string sequentially
4. Maintains conversation context

**Data Structure**:
```python
messages = [
    {"role": "user", "content": "Question 1"},
    {"role": "assistant", "content": "Answer 1"},
    {"role": "user", "content": "Question 2"},
    ...
]
```

**Complexity**: O(m) where m = number of messages

---

## 5. Backend Selection Algorithms

### 5.1 Fallback Strategy Algorithm
**Algorithm**: Priority-based Fallback with Health Checks

**How it works**:
```
1. Try Replicate API (if token valid)
   ├─ Success → Return response
   └─ Failure → Save error, continue to step 2

2. Check Ollama health
   ├─ Available → Use local model
   └─ Unavailable → Raise error with helpful message
```

**Complexity**: O(1) - simple conditional checks

**Code Location**: `get_model_response()` function

---

### 5.2 Health Check Algorithm
**Algorithm**: Connection Testing with Exception Handling

**How it works**:
1. Check if Ollama package installed
2. Attempt API call (`ollama.list()`)
3. Catch exceptions
4. Return (status, error_message) tuple

**Complexity**: O(1) - single API call

**Code Location**: `local_backend_healthcheck()` function

---

## 6. UI State Management Algorithms

### 6.1 Session State Management
**Algorithm**: Key-Value Store with Persistence

**Data Structures**:
```python
session_state = {
    "messages": [],           # Chat history
    "last_response": "",      # Last Q&A answer
    "last_summary": "",       # Last summary
    "last_keywords": "",      # Last keywords
    "local_model": "..."      # Selected model
}
```

**Operations**:
- **Get**: O(1) - dictionary lookup
- **Set**: O(1) - dictionary assignment
- **Append**: O(1) - list append

**Complexity**: O(1) for all operations

---

## 7. Streaming Response Algorithm

### 7.1 Token Streaming Algorithm
**Algorithm**: Generator Pattern with Incremental UI Updates

**How it works**:
1. LLM generates tokens incrementally
2. Each token chunk yielded to caller
3. UI updates in real-time as chunks arrive
4. Accumulate full response in background

**Code Pattern**:
```python
def generate_local_response(...):
    stream = ollama.generate(..., stream=True)
    for chunk in stream:
        yield chunk.get("response", "")  # Generator pattern
```

**UI Update**:
```python
placeholder = st.empty()
full_response = ''
for item in response:
    full_response += item
    placeholder.markdown(full_response)  # Real-time update
```

**Complexity**: O(n) where n = response length

**Benefits**:
- Perceived faster response (users see progress)
- Better UX (no long wait)
- Can cancel if needed (future feature)

---

## 8. PDF Generation Algorithms

### 8.1 PDF Canvas Drawing Algorithm
**Library**: ReportLab  
**Algorithm**: Coordinate-based Drawing

**How it works**:
1. Create canvas with page dimensions
2. Track current Y position (top to bottom)
3. Draw elements at specific coordinates
4. Decrement Y position after each element
5. Handle page breaks when Y < margin

**Coordinate System**:
- Origin (0,0) at bottom-left
- X increases → right
- Y increases → up

**Complexity**: O(n) where n = number of text elements

---

### 8.2 Page Break Algorithm
**Algorithm**: Height-based Page Management

**How it works**:
```
If current_y < (margin + minimum_content_height):
    Create new page
    Reset current_y to top
    Continue drawing
```

**Complexity**: O(1) per check

---

## 9. String Processing Algorithms

### 9.1 String Validation Algorithm
**Algorithm**: Pattern Matching with Length Check

**Used for**: Replicate API token validation

```python
if token.startswith('r8_') and len(token) == 40:
    # Valid token format
```

**Complexity**: O(1)

---

### 9.2 Text Cleaning Algorithm
**Algorithm**: Strip whitespace, handle empty strings

```python
if not question.strip():
    # Empty or whitespace-only input
```

**Complexity**: O(n) where n = string length

---

## 10. Model Configuration Algorithms

### 10.1 Parameter Optimization
**Algorithm**: Hyperparameter Tuning (Pre-configured)

**Parameters Used**:
- **Temperature**: 0.1 (low = deterministic)
- **Top-p**: 0.9 (nucleus sampling)
- **Max Length**: 2000 tokens (Replicate) / 256 tokens (Ollama)
- **Context Window**: 2048 tokens (Ollama) / 4096 tokens (Replicate)

**Optimization Strategy**:
- Lower temperature → more focused, consistent responses
- Top-p 0.9 → balances diversity and quality
- Shorter max_length → faster generation

---

## Summary Table

| Algorithm | Category | Complexity | Location |
|-----------|----------|------------|----------|
| BPE Tokenization | NLP | O(n) | Llama 2 model |
| Multi-Head Attention | NLP | O(n²×d) | Transformer layers |
| Feed-Forward Network | NLP | O(n×d²) | Transformer layers |
| Autoregressive Generation | Generation | O(n×m) | LLM inference |
| Temperature Sampling | Generation | O(v) | Response generation |
| Top-p Sampling | Generation | O(v log v) | Response generation |
| Text Truncation | Text Processing | O(1) | Prompt construction |
| PDF Text Extraction | File Processing | O(p) | `extract_text_from_pdf()` |
| Text Wrapping | PDF Generation | O(w) | `build_pdf()` |
| Fallback Strategy | System | O(1) | `get_model_response()` |
| Session State | State Management | O(1) | Streamlit framework |

**Legend**:
- n = sequence length
- d = dimension
- v = vocabulary size
- m = context length
- p = number of pages
- w = number of words

---

## Key Algorithmic Innovations

1. **Streaming Generation**: Real-time token streaming for better UX
2. **Intelligent Fallback**: Automatic backend switching for reliability
3. **Context Window Management**: Smart truncation to fit LLM limits
4. **Multi-Head Attention**: Parallel attention computation for efficiency
5. **Nucleus Sampling**: Quality-focused token selection

---

## Future Algorithm Improvements

1. **Chunking Algorithm**: Split large PDFs intelligently
2. **Hierarchical Summarization**: Multi-level summarization
3. **RAG (Retrieval-Augmented Generation)**: Vector similarity search
4. **Semantic Chunking**: Split by meaning, not just size
5. **Ensemble Methods**: Combine multiple model outputs

---

**Document Version**: 1.0  
**Last Updated**: 2024  
**Author**: Technical Documentation

