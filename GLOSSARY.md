# Workhub

Workhub is a personal workstation for understanding what needs attention and acting on it across applications with help from multiple AI agents.

## Language

**Project**:
A body of related work that can span several **Sources**, such as a launch discussed in Slack, planned in Jira, and implemented through GitHub.
_Avoid_: Repository, Jira project

**Project Workspace**:
The persistent view of a **Project** that brings together its **Tasks**, decisions, discussions, documents, pull requests, **Sessions**, timeline, and **Memory**.
_Avoid_: Repository, folder

**Source**:
An application where information about work originates, such as GitHub, Google Docs, Google Sheets, Gmail, Jira, Confluence, or Slack.
_Avoid_: Agent, integration

**Integration**:
A supported way for Workhub to read from or act in an external service. The service is the **Source**; the **Integration** defines which operations are available.
_Avoid_: Source, account

**Connection**:
An authorized link between Workhub and a particular account or workspace through an **Integration**. Two **Connections** to the same service can have different permissions.
_Avoid_: Integration, credential

**AI Model**:
The capability used for a particular kind of reasoning or generation, such as summarizing a discussion. Choosing an **AI Model** does not assign work to an **Agent**.
_Avoid_: Agent, assistant

**Agent**:
An AI tool that can investigate a question or carry out work on the user's behalf. Grok Build, Codex, Claude Code, and Claude are the primary examples.
_Avoid_: Model, source

**Inbox Item**:
One matter that may need the user's attention, with related updates from one or more **Sources** grouped together. It does not imply a commitment to act.
_Avoid_: Notification, work item, task

**Suggested Task**:
A proposed goal inferred from evidence such as a promise in a discussion. It is separate from the user's **Tasks** until accepted by the user or a rule they enabled.
_Avoid_: Assigned task, reminder

**Task**:
A goal for which the user remains accountable, even when **Agents** perform the work. It can have subtasks and dependencies and does not require an external ticket or an **Agent**.
_Avoid_: Chat, ticket, run, suggested task

**Completion Policy**:
The rule for deciding when a **Task** meets its acceptance criteria and whether the user must confirm completion.
_Avoid_: Run status

**My Focus**:
The subset of **Tasks** the user intends to work on today.
_Avoid_: Inbox, all open tasks

**Daily Briefing**:
A summary of important changes since the user's previous visit, with links to supporting evidence.
_Avoid_: Activity log

**Session**:
A conversation or working history maintained by one **Agent**, whether started inside or outside Workhub.
_Avoid_: Task, run

**Run**:
One attempt by an **Agent** to carry out an assignment for a **Task**. A **Run** can finish without completing the **Task**.
_Avoid_: Session, task

**Handoff**:
The transfer of relevant objectives, evidence, decisions, progress, and outputs from one **Agent** to another for the same **Task**.
_Avoid_: Transcript copy

**Orchestrator**:
The role that turns a goal into an **Execution Plan**, coordinates **Agents**, and presents results or unresolved decisions to the user.
_Avoid_: Default agent, model

**Execution Plan**:
The proposed steps, assignments, dependencies, and stopping conditions for a particular goal. Accepting the plan does not grant **Approval** for every **Action** it contains.
_Avoid_: Workflow, blanket approval

**Workflow**:
A reusable set of steps initiated manually, on a schedule, by an event, or when a condition is met.
_Avoid_: Execution plan, prompt

**Activity Record**:
A record of what prompted a decision or operation, who performed it, what evidence and **Approval** applied, and what happened.
_Avoid_: Transcript

**Evidence**:
Material from an authorized **Source** that supports or challenges a claim, together with its origin and verification time.
_Avoid_: Proof, inference

**Insight**:
A possible issue or opportunity inferred from **Evidence**, with an explanation and a suggested next step.
_Avoid_: Fact, task

**Memory**:
Context retained beyond a conversation, with a distinction between facts backed by **Evidence**, explicit user decisions, and **Agent** inferences. It excludes **Secrets**.
_Avoid_: Chat history

**Secret**:
A confidential value such as a password, access token, or API key that the user entrusts to the **Credential Vault**.
_Avoid_: Memory, preference

**Credential Vault**:
The user's separate collection of **Secrets** for managing access to accounts and services. Keeping a **Secret** here does not authorize an **Agent** to read it.
_Avoid_: Memory, knowledge base

**Action**:
A change made on the user's behalf, such as posting a reply or updating a ticket. Preparing a private draft is distinct from carrying out the **Action**.
_Avoid_: Suggestion, draft

**Approval**:
The user's authorization for a specific **Action** or for a defined scope of recurring **Workflow** actions.
_Avoid_: Recommendation, intent
