"""Inspect the local inference client configuration. Not a network capture."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import llm_client

def main():
    client = llm_client._client(1)
    checks = {'fixed_loopback': str(client.base_url).rstrip('/') == 'http://127.0.0.1:11434',
              'proxy_environment_ignored': client.trust_env is False,
              'redirects_disabled': client.follow_redirects is False}
    client.close()
    for name in ('qwen3:cloud', 'https://example.com/model', 'remote/model'):
        try: llm_client._resolve_model(name); checks['rejected_'+name] = False
        except ValueError: checks['rejected_'+name] = True
    print(json.dumps({'checks':checks,'limitation':'Does not inspect Ollama server configuration, model manifests, DNS, installed dependencies, or outbound traffic. Capture traffic independently.'},indent=2))
    return 0 if all(checks.values()) else 1
if __name__ == '__main__': sys.exit(main())
