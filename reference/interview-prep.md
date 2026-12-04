# Interview Preparation — .NET / Azure Developer
Generic topics only. Personal talking points are in the vault's interview guide,
`outputs/interview/interview-prep.md`, when there is one; otherwise draw them from
`python -m jobomatic profile show full`.

Load this file when preparing for a specific interview stage. Tailor to the role.

---

## Phone Screen / HR

- "Tell me about your .NET experience." Lead with production work, then portfolio, then coursework.
- "What Azure services have you worked with?" Keep work use apart from courses and labs.
- "Pursuing certifications?" Answer from the profile's cert table.
- "Why this company/role?" Prepare two specific reasons for each company.

---

## Technical Round — .NET Topics

- ASP.NET Core middleware pipeline
- Dependency injection patterns
- EF Core: migrations, relationships, performance (N+1, AsNoTracking)
- REST API design principles and versioning
- API security: JWT, OAuth2, Azure AD integration
- Debugging: structured logging, exception middleware

---

## Technical Round — Azure Topics

- Azure Functions: triggers, bindings, Durable Functions basics
- App Service vs Functions vs Container Apps — when to use each
- Azure Storage: Blob, Queue, Table — use cases
- Azure AD / Entra ID: app registrations, managed identities, RBAC
- Azure Monitor: Log Analytics, Application Insights, alerts
- Resilient architecture: retry policies, circuit breakers, health checks

---

## System Design Approach

1. Clarify requirements (functional + non-functional)
2. Sketch high-level (clients → API → services → data)
3. Map to Azure services explicitly
4. Address: scalability · security · cost optimization · monitoring
5. Call out trade-offs

**Common prompts:**
- "Design a file processing pipeline on Azure."
- "Architect a multi-tenant SaaS API on Azure."
- "Design a notification system using Azure Functions and queues."

---

## Behavioural Round (STAR format)

Pre-build answers for:
- Debugging a complex production issue
- Learning a new technology quickly
- Improving the team's development process
- Disagreeing with a technical decision — and what happened
- Mentoring or helping a colleague
