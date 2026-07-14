document.addEventListener('DOMContentLoaded', function() {
    const chatInput = document.getElementById('chatInput');
    const sendChatBtn = document.getElementById('sendChatBtn');
    const chatMessages = document.getElementById('chatMessages');
    const micBtn = document.getElementById('micBtn');
    
    if (!chatMessages) return;

    // Scroll to bottom initially
    chatMessages.scrollTop = chatMessages.scrollHeight;

    function formatMarkdown(text) {
        // Simple markdown parsing to convert markdown elements to HTML
        let html = text;
        
        // Headers
        html = html.replace(/^### (.*$)/gim, '<h5 class="mt-3 font-semibold text-primary">$1</h5>');
        html = html.replace(/^## (.*$)/gim, '<h4 class="mt-3 font-bold text-primary">$1</h4>');
        html = html.replace(/^# (.*$)/gim, '<h3 class="mt-4 font-extrabold text-primary">$1</h3>');
        
        // Bold
        html = html.replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>');
        
        // Lists
        html = html.replace(/^\- (.*$)/gim, '<li>$1</li>');
        
        // Wrap adjacent li elements into ul
        html = html.replace(/(<li>.*<\/li>)/sim, '<ul class="pl-3 my-2">$1</ul>');
        
        // Linebreaks
        html = html.replace(/\n/gim, '<br>');
        
        return html;
    }

    function appendMessage(text, isUser, sources = []) {
        const bubble = document.createElement('div');
        bubble.className = `chat-bubble ${isUser ? 'chat-bubble-user' : 'chat-bubble-ai shadow-sm'}`;
        
        const content = document.createElement('div');
        content.innerHTML = isUser ? text : formatMarkdown(text);
        bubble.appendChild(content);
        
        if (!isUser && sources && sources.length > 0) {
            const sourcesDiv = document.createElement('div');
            sourcesDiv.className = 'chat-sources';
            sourcesDiv.innerHTML = '<span class="text-xs font-bold text-slate-500 mr-2">Clinical Reference Contexts:</span>';
            sources.forEach(src => {
                const s = document.createElement('span');
                s.className = 'badge bg-secondary text-light';
                s.innerText = src;
                sourcesDiv.appendChild(s);
            });
            bubble.appendChild(sourcesDiv);
        }
        
        chatMessages.appendChild(bubble);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function sendChatMessage() {
        const query = chatInput.value.trim();
        if (!query) return;
        
        appendMessage(query, true);
        chatInput.value = '';
        
        // Show typing indicator loading
        const loader = document.createElement('div');
        loader.className = 'chat-bubble chat-bubble-ai typing-indicator-bubble';
        loader.innerHTML = '<div class="spinner-grow spinner-grow-sm text-secondary" role="status"></div><span class="ms-2 text-slate-400 text-sm">Consulting AI Clinical database...</span>';
        chatMessages.appendChild(loader);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        
        // Fetch API
        fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ message: query })
        })
        .then(res => res.json())
        .then(data => {
            // Remove loader
            loader.remove();
            appendMessage(data.response, false, data.sources);
        })
        .catch(err => {
            loader.remove();
            appendMessage("Clinical Advisor connection timeout. Please check server logs.", false);
        });
    }

    sendChatBtn.addEventListener('click', sendChatMessage);
    chatInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            sendChatMessage();
        }
    });

    // Mock Audio Recording Interface
    if (micBtn) {
        let isRecording = false;
        micBtn.addEventListener('click', function() {
            if (!isRecording) {
                isRecording = true;
                micBtn.innerHTML = '<i class="fas fa-stop text-danger"></i>';
                micBtn.classList.add('bg-red-500');
                chatInput.placeholder = 'Listening for cough characteristics / vocal symptoms...';
                
                // Alert voice start
                if (typeof Swal !== 'undefined') {
                    Swal.fire({
                        title: 'Recording Audio...',
                        text: 'Simulating cough acoustic captures (coughing once now fits wet/dry patterns)',
                        icon: 'info',
                        toast: true,
                        position: 'top-end',
                        showConfirmButton: false,
                        timer: 4000
                    });
                }
            } else {
                isRecording = false;
                micBtn.innerHTML = '<i class="fas fa-microphone"></i>';
                micBtn.classList.remove('bg-red-500');
                chatInput.placeholder = 'Ask AI Doctor about symptoms or lab files...';
                chatInput.value = 'Analyzing cough: Short dry raspy breathing';
            }
        });
    }
});
