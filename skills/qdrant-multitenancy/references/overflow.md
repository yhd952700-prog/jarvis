## What NOT to Do
- Treat a payload filter as your whole security model. In Qdrant, (unless you're using per-tenant collections), tenant isolation is payload-based. It is an application-layer responsibility, and the filter is only one small part of it.
- Set `m=0` when your application also runs queries without a tenant filter (admin search, cross-tenant analytics), since those lose the global graph and get slower. Don't switch `m` on a live collection either: it drops the existing graph and forces a full reindex.
- Recommend collection-per-tenant for thousands of tenants: per-collection overhead (memory, open file handles, cluster state) does not scale, while payload partitioning or tiered multitenancy does.
