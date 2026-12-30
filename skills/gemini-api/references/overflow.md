| Task | Reference & Line Range |
| :--- | :--- |
| TS/JS (`L12-L32`), Go (`L34-L67`), Java (`L69-L102`), C# (`L104-L123`) | [references/sdks.md](references/sdks.md) |
| Chat (`L11-L26`), streaming (`L28-L38`), multimodal/`media_resolution` (`L40-L89`), async `client.aio` (`L91-L111`), `count_tokens`/usage (`L113-L133`) | [references/text_and_multimodal.md](references/text_and_multimodal.md) |
| JSON schema (`L10-L36`), function calling (`L38-L92`), Search & Agent Search grounding (`L94-L132`), code exec & URL context (`L134-L161`) | [references/structured_and_tools.md](references/structured_and_tools.md) |
| Nano Banana images (`L11-L111`), Omni t2v (`L113-L150`), Omni i2v/ref/edit/async/multi-turn (`L113-L213`), Veo (`L215-L245`), TTS single/multi-speaker (`L247-L326`), Lyria (`L328-L349`) | [references/media_generation.md](references/media_generation.md) |
| Text, image, and segmented video embeddings (`EmbedContentConfig`) | [references/embeddings.md](references/embeddings.md) |
| Explicit caching (`L10-L47`), batch (`L49-L74`), thinking (`L76-L108`), MCP tools (`L110-L138`) | [references/advanced_features.md](references/advanced_features.md) |
| Safety filters (`HarmCategory`, `HarmBlockThreshold`) & ratings | [references/safety.md](references/safety.md) |
| Bounding box detection (`[y_min, x_min, y_max, x_max]`, `0-1000`) | [references/bounding_box.md](references/bounding_box.md) |
| Live API WebSockets: conversational (`L8-L55`), speech translation (`L57-L109`) | [references/live_api.md](references/live_api.md) |
| Supervised Fine-Tuning (SFT) & Preference Tuning (`client.tunings.tune`) | [references/model_tuning.md](references/model_tuning.md) |

## Official Docs & Endpoints

- [Gemini platform Overview](https://docs.cloud.google.com/gemini/platform/overview.md) | [REST Reference](https://docs.cloud.google.com/gemini-enterprise-agent-platform/reference/rest.md) (global: `https://aiplatform.googleapis.com/v1beta1/projects/{PROJECT}/locations/global/publishers/google/models/{MODEL}:generateContent`; regional: `https://{LOCATION}-aiplatform.googleapis.com/...`) | [Python Samples](https://github.com/GoogleCloudPlatform/python-docs-samples/tree/main/genai)
- If `search_documents` / `get_document` (Developer Knowledge MCP) are available, query them when unlisted API details are needed.
