5.  **Start Connection Forwarder**: Start the ADB forwarder script
    ([scripts/demo_adb_forwarder.py](scripts/demo_adb_forwarder.py)) to forward
    connection to the remote device. Always rely on the exact command and
    instructions provided in [start_adb_forwarder.md]. Ensure you record the
    **Command ID**.

6.  **Wait for Online and Parse Port**: Wait for the forwarder to be online and
    extract the listening port. Always rely on the exact logic and instructions
    provided in [start_adb_forwarder.md].

7.  **Provide Instructions to User**:

    Once online, run `adb -s localhost:{port} shell getprop ro.product.model` to
    retrieve the device model name. Then, print a message directly to the user
    in the chat (do NOT create any artifact file) with the following
    instructions:

    ### Device is ready!

    ```
    Device Model: {device_model}
    OS Version: {version_id}
    ADB Address: localhost:{port}
    Session Expiration: {expire_time_human_readable_local}
    ```

8.  **Save Session State**: Save the `{session_name}` and `{command_id}` in your
    conversation memory/context so you can clean it up later.

## Viewing the Device Screen of a Reserved Device

The coding agent can directly interact with the remote device using `adb`. Users
may use a utility to display the screen and manually control the reserved device
in DDP. See [view_device.md] for an example utility.

## Stopping a Device Session

When the user asks to stop, cleanup, or release the device:

1.  **Identify Session**: Retrieve the active `{session_name}` and
    `{command_id}` from your context. If you don't have them, list active
    sessions first (see helper command below) to find the session name.

2.  **Cancel Session via API**: Cancel the session via the API. Always rely on
    the exact curl command and instructions provided in [cancel_session.md].

3.  **Terminate Connection Forwarder**: Terminate the background process
    matching `{command_id}` using your environment's process management
    capability.

4.  **Confirm**: Confirm to the user that the session has been cancelled and
    resources released.

## Change Device Session Expiration Time

When the user asks to change the expiration time of an active device session:

**Rule**: **Explicit User Confirmation Required**. Extending a device session
incurs additional billing charges and creates cloud resources (see
[Developer Device Platform pricing](https://docs.cloud.google.com/developer-device-platform/pricing.md.txt)).
The agent MUST ALWAYS warn the user explicitly about the extra billing costs
that will be incurred on the active Google Cloud project (e.g.,
`${PROJECT_ID}`). You MUST STOP and ask for explicit approval before proceeding
with any session extension commands.

1.  **Extract Parameters**:

    *   `session_name`: The active session name.
    *   `ttl`: The new remaining duration (e.g., `3600s`). Derive the `ttl` if
        it's provided in another format.

2.  **Change Session via API**: Change the session via the API using
    `updateMask=ttl`. Always rely on the exact curl commands and instructions
    provided in [update_session_expiration.md].

3.  **Restart Connection Forwarder**:

    *   Run `adb disconnect localhost:{port}` to ensure the old forwarder
        connection is closed.
    *   Stop the old connection forwarder corresponding to `{command_id}`.
    *   Start a new connection forwarder by following Steps 5 and 6 in
        "Starting a Device Session" (calculating the new `--ttl` duration in
        seconds, storing the newly returned Command ID, and parsing the new
        `localhost:{port}`; the forwarder listens on a new port each time it
        starts).

4.  **Confirm**: Confirm to the user that the session duration has been updated
    and the connection forwarder has been restarted with the new TTL, and give
    them the new ADB address `localhost:{port}`.

## Helper: List Active Sessions

To find active sessions if you lost context, always rely on the curl command and
instructions provided in [list_sessions.md].

## References

*   [gcloud device-run CLI]
*   [Device Streaming API]
*   [Developer Device Platform pricing]
*   [describe_device.md]
*   [reserve_device.md]
*   [session_status.md]
*   [start_adb_forwarder.md]
*   [view_device.md]
*   [cancel_session.md]
*   [update_session_expiration.md]
*   [list_sessions.md]
*   [scripts/demo_adb_forwarder.py]
*   [scripts/requirements.txt]

[gcloud device-run CLI]: https://docs.cloud.google.com/sdk/gcloud/reference/beta/device-run
[Device Streaming API]: https://docs.cloud.google.com/device-streaming/docs/reference/rest.md.txt
[Developer Device Platform pricing]: https://docs.cloud.google.com/developer-device-platform/pricing.md.txt
[describe_device.md]: references/describe_device.md
[reserve_device.md]: references/reserve_device.md
[session_status.md]: references/session_status.md
[start_adb_forwarder.md]: references/start_adb_forwarder.md
[view_device.md]: references/view_device.md
[cancel_session.md]: references/cancel_session.md
[update_session_expiration.md]: references/update_session_expiration.md
[list_sessions.md]: references/list_sessions.md
[scripts/demo_adb_forwarder.py]: scripts/demo_adb_forwarder.py
[scripts/requirements.txt]: scripts/requirements.txt
