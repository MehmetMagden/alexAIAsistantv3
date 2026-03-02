# 🤖 Alex AI - Intelligent Email Assistant

> **Your Personal AI-Powered Email Manager**  
> Built with Flutter, FastAPI, and Llama-3 AI Model

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Flutter 3.0+](https://img.shields.io/badge/flutter-3.0+-blue.svg)](https://flutter.dev/)
[![AI Model: Llama-3](https://img.shields.io/badge/AI-Llama--3-green.svg)](https://ollama.ai/)

## 🌟 Features

### ✨ Core Capabilities
- **📧 Smart Email Management**: Read, analyze, and categorize your emails
- **🤖 AI-Powered Responses**: Generate contextual email replies
- **🔍 Inbox Triage**: Automatically prioritize important emails
- **💬 Natural Conversations**: Chat with Alex about your emails
- **🔒 Privacy-First**: Everything runs on your local server

### 🎯 Advanced Features
- **Interactive Draft Editing**: Refine email drafts through conversation
- **Multi-Mode Operation**: Secretary mode vs Direct mode
- **Real-time Streaming**: Live AI responses
- **Cross-Platform**: Web and mobile support
- **Secure Authentication**: API key protection

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Flutter UI    │◄──►│   FastAPI       │◄──►│   Ollama        │
│   (Frontend)    │    │   (Backend)     │    │   (AI Model)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Firebase      │    │   Gmail IMAP    │    │   Llama-3 8B    │
│   (Hosting)     │    │   (Email API)   │    │   (Local AI)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Flutter 3.0+
- Ollama with Llama-3 model
- Gmail account with App Password

### 1. Clone Repository
```bash
git clone https://github.com/MehmetMagden/alexAIAsistant
cd alex-ai
```

### 2. Backend Setup
```bash
# Install Python dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your Gmail credentials

# Start Ollama (in separate terminal)
ollama serve
ollama pull llama3:8b

# Run backend server
python server.py
```

### 3. Frontend Setup
```bash
# Install Flutter dependencies
flutter pub get

# Run on web
flutter run -d chrome

# Or build for production
flutter build web --release
```

### 4. Deploy to Firebase (Optional)
```bash
# Install Firebase CLI
npm install -g firebase-tools

# Login and initialize
firebase login
firebase init hosting

# Deploy
firebase deploy --only hosting
```

## 📱 Usage Examples

### Basic Email Check
```
You: "Check my inbox"
Alex: "You have 5 unread emails. 2 are important:
       • Meeting request from John (urgent)
       • Project update from Sarah"
```

### Draft Email Reply
```
You: "Reply to John's meeting request"
Alex: "Here's a draft reply:
       [Draft content...]
       Should I send this?"
You: "Make it more formal"
Alex: "Here's the revised version:
       [Improved draft...]"
```

### Inbox Triage
```
You: "Summarize my unread emails"
Alex: "You have 12 unread emails:
       Important (3): Work meetings, client requests
       Regular (9): Newsletters, notifications"
```

## 🔧 Configuration

### Environment Variables
```bash
# Required
GMAIL_EMAIL=your-email@gmail.com
GMAIL_APP_PASSWORD=your-16-char-password

# Optional
API_KEY=your-secret-key
OLLAMA_HOST=http://localhost:11434
AI_TEMPERATURE=0.6
```

### Gmail App Password Setup
1. Enable 2-Step Verification in Google Account
2. Go to Security → App passwords
3. Select "Mail" and "Other (custom name)"
4. Enter "Alex AI" as the app name
5. Copy the 16-character password

## 🛡️ Security Features

- **🔐 API Key Authentication**: Prevents unauthorized access
- **🏠 Local AI Processing**: Your data never leaves your server
- **🔒 Encrypted Communications**: HTTPS/TLS for all connections
- **👤 User Isolation**: Each user's data is separate
- **🚫 Anti-Hallucination**: Strict rules prevent fake information

## 🎨 Customization

### Changing AI Personality
Edit `get_dynamic_prompt()` in `server.py`:
```python
def get_dynamic_prompt(user_name: str, is_secretary: bool = False):
    # Customize Alex's personality here
    return f"You are Alex, a helpful assistant to {user_name}..."
```

### UI Theming
Modify colors in `main.dart`:
```dart
theme: ThemeData.dark().copyWith(
  scaffoldBackgroundColor: const Color(0xFF0D1117),
  primaryColor: const Color(0xFF238636),
)
```

## 📊 Performance

- **Response Time**: < 2 seconds for email analysis
- **Memory Usage**: ~2GB RAM (with Llama-3 8B)
- **GPU Support**: NVIDIA RTX 3060+ recommended
- **Concurrent Users**: 1-5 (local deployment)

## 🔮 Roadmap

### Version 2.1 (Next Release)
- [ ] Google Calendar integration
- [ ] Voice commands (STT/TTS)
- [ ] Email templates
- [ ] Advanced filtering rules

### Version 2.2 (Future)
- [ ] Multi-language support
- [ ] Outlook/Yahoo email support
- [ ] Mobile app (Android/iOS)
- [ ] Team collaboration features

### Version 3.0 (Vision)
- [ ] RAG (Retrieval-Augmented Generation)
- [ ] Long-term memory
- [ ] Automated workflows
- [ ] Enterprise deployment

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

### Development Setup
```bash
# Fork the repository
git clone https://github.com/MehmetMagden/alexAIAsistant

# Create feature branch
git checkout -b feature/amazing-feature

# Make changes and test
python -m pytest tests/
flutter test

# Submit pull request
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Meta AI** for the Llama-3 model
- **Ollama** for local AI infrastructure
- **Flutter Team** for the amazing framework
- **FastAPI** for the high-performance backend
- **Power Coders** for the inspiration

## 📞 Support

- 📧 Email: support@alex-ai.dev
- 💬 Discord: [Alex AI Community](https://discord.gg/alex-ai)
- 🐛 Issues: [GitHub Issues](https://github.com/yourusername/alex-ai/issues)
- 📖 Docs: [Documentation](https://docs.alex-ai.dev)

---

<div align="center">
  <strong>Built with ❤️ by the Alex AI Team</strong><br>
  <em>Making email management intelligent and effortless</em>
</div>