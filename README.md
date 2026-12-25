# AI agent opensource
A small Python AI agent that inspects a project directory with your approval. It asks a Claude model what to do next, offers two read-only tools (list files and read a small text file), and asks you to approve every tool call. It does not write files or execute commands.
## Run
Requires Python 3.9+ and an Anthropic API key. Set ANTHROPIC_API_KEY in your shell, then choose a model ID available to your API account:
```sh
python3 agent.py --model YOUR_MODEL_ID "Summarize this project"
```
The script uses the Anthropic API directly. **Claude Ultra subscriptions do not include API usage; API calls may incur separate charges.** Never commit your API key. Before approving a file read, check the requested path: approved content will be sent to the model.
## Scope
This is an early example, not a production-ready agent. It lists only the current directory and reads UTF-8 files of at most 20 KB inside it. The loop stops after six model turns. Errors and untrusted model output need more work before broader use.
## Contributing
Issues and pull requests are welcome. Please describe the problem or proposed change and test your code locally. Ideas: tests with a mocked API response, clearer error handling, and configurable tool limits.
## License
MIT. See [LICENSE](LICENSE).
