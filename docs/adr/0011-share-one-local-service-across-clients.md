# Share one local service across clients

Workhub starts as a modular monolith on the user's Mac, with one background service and explicit module ownership rather than independently deployed services. The browser, a future desktop shell, and local MCP clients use the same operations and permission checks so closing a window does not stop work or change who can approve it.

No Workhub cloud deployment is required. The initial service accepts local access only; authenticated remote access is a future capability, not an enabled listener.
