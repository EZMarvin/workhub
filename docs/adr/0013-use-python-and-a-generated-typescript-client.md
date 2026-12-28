# Use a Python backend and a generated TypeScript client

Workhub's orchestration, data processing, and local AI experiments favor Python, while the interactive workspace favors TypeScript. We accept two toolchains instead of an all-TypeScript application, but keep domain rules in Python and generate the browser client from the backend's OpenAPI contract. CI must detect contract drift rather than relying on developers to update two copies of each model.
