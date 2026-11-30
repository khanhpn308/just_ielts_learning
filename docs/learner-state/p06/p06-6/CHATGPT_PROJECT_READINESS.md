# P06.6D — ChatGPT Project readiness checkpoint

## TRIGGER

Record the existing ChatGPT transport and issuer readiness without activating any learner-state plugin or modifying the approved baseline.

## MUST READ

- [P06.6 implementation plan](P06_6_IMPLEMENTATION_PLAN.md)
- [P02.1B compatibility matrix](../../p02-1/p02-1b/CLIENT_COMPATIBILITY_MATRIX.md)
- [Tunnel setup](../../p02-1/TUNNEL_SETUP.md), [authorization server compatibility](../../p02-1/AUTHORIZATION_SERVER_COMPATIBILITY.md), [ChatGPT configuration](../../p02-1/CHATGPT_PLUGIN_CONFIGURATION.md)
- [Codex local qualification](CODEX_LOCAL_QUALIFICATION.md)

## OBSERVED — 2026-11-30

The connected IELTS Tunnel Demo connector exposed echo, uppercase, and server-info tool definitions. A call to echo using a fixed non-personal synthetic string returned a transport error: tunnel-client has not been seen for 300 seconds. No successful tool result was returned; later demo calls were not attempted. Tool discovery does not establish runtime reachability. This observation does not identify the reason for the missing heartbeat or prove that any particular local process is stopped.

Current disposition: `P06_6D_BLOCKED_TUNNEL_NOT_REACHABLE`. Earlier P02.1A transport success is historical only. The P02.1B hosted learner OAuth issuer qualification remains open independently. No user account or workspace entitlements have been verified in this checkpoint.

## EXECUTE WHEN PREREQUISITES EXIST

1. Restore the previously authorized demo runtime through the existing owner-controlled setup, then re-run only non-personal demo discovery and calls in the intended Project. Verify runtime readiness independently; do not infer it from a connector listing.
2. Establish an approved eligible client and the previously required issuer and restricted learner data-plane contract before learner-state access. Do not substitute demo auth or a generic bearer for the hosted issuer requirements.
3. Qualify scoped synthetic reads and exact receipt read-back before a separately approved native write pilot. Record actual client/build, installation, resource, owner-bound scope, native interaction and read results. Keep independent model-context and client cache/trace limitations explicit.
4. If unavailable, retain the existing private file/checkpoint learning workflow without labeling it an authoritative database save. P06.6C synthetic results do not satisfy AC-15/17 or hosted acceptance.

## LIMIT / OUTPUT

No runtime startup, configuration modification, credential acquisition, public ingress, new deployment, real learner-state call or production write was performed. Continue other independent adapter work where feasible. Do not claim a live ChatGPT learner-state connection or ask for secrets in chat.
