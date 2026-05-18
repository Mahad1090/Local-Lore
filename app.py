#!/usr/bin/env python3
"""
Flask backend for portable offline LLM chat application.
Serves HTML UI and proxies streaming chat to Ollama.
"""

import os
import sys
from pathlib import Path
import json
import requests
from flask import Flask, request, jsonify, send_file, Response

# Resolve paths for PyInstaller bundling
if getattr(sys, 'frozen', False):
    base_dir = Path(sys._MEIPASS)
else:
    base_dir = Path(__file__).parent

app = Flask(__name__, static_url_path='', static_folder=str(base_dir / 'static'))

# Ollama configuration
OLLAMA_BASE_URL = "http://localhost:11434"
MODEL_NAME = "llama3.1:8b"

# Server-side conversation state (optional, for future features)
conversation_state = []


@app.route('/')
def index():
    """Serve the main HTML UI."""
    return send_file(str(base_dir / 'static' / 'index.html'), mimetype='text/html')


@app.route('/chat', methods=['POST'])
def chat():
    """
    POST endpoint for chat requests.
    
    Expected JSON:
    {
        "messages": [
            {"role": "user", "content": "..."},
            {"role": "assistant", "content": "..."},
            ...
        ],
        "system": "You are a helpful assistant."
    }
    
    Returns: Server-Sent Events (SSE) stream with tokens
    """
    try:
        data = request.get_json()
        messages = data.get('messages', [])
        system_prompt = data.get('system', 'You are a helpful assistant.')
        
        # Build payload for Ollama API
        # Ollama expects: { "model": "...", "messages": [...], "stream": true }
        payload = {
            "model": MODEL_NAME,
            "messages": messages,
            "stream": True,
        }
        
        # Add system message if needed (Ollama may handle this differently)
        if system_prompt and not any(m.get('role') == 'system' for m in messages):
            payload['messages'].insert(0, {"role": "system", "content": system_prompt})
        
        # Stream from Ollama
        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json=payload,
            stream=True,
            timeout=60
        )
        resp.raise_for_status()
        
        def generate():
            """Generator function to stream tokens as SSE."""
            for line in resp.iter_lines():
                if line:
                    try:
                        chunk = json.loads(line)
                        # Ollama returns: {"model": "...", "message": {"role": "...", "content": "token"}, ...}
                        if 'message' in chunk and 'content' in chunk['message']:
                            token = chunk['message']['content']
                            if token:
                                yield f"data: {json.dumps({'token': token})}\n\n"
                        
                        # Signal completion if this is the last chunk
                        if chunk.get('done', False):
                            yield "data: [DONE]\n\n"
                    except json.JSONDecodeError:
                        pass
        
        return Response(generate(), mimetype='text/event-stream')
    
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Ollama error: {str(e)}"}), 503
    except Exception as e:
        return jsonify({"error": f"Server error: {str(e)}"}), 500


@app.route('/clear', methods=['POST'])
def clear():
    """
    POST endpoint to clear conversation state.
    (Currently a no-op on server side, but provided for future use.)
    """
    global conversation_state
    conversation_state = []
    return jsonify({"status": "cleared"}), 200


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({"status": "ok"}), 200


if __name__ == '__main__':
    print("Starting Flask app on http://localhost:5000")
    print(f"Ollama: {OLLAMA_BASE_URL}")
    print(f"Model: {MODEL_NAME}")
    # threaded=True for concurrent requests
    app.run(host='127.0.0.1', port=5000, threaded=True, debug=False)
