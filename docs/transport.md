# Transport architecture

The transport layer is split into three pieces: a byte-pipe protocol, a SCPI
framing client that owns all semantics, and concrete backends. Swapping a
backend never changes SCPI behaviour because the backend moves frames only.

## `ScpiTransport` (protocol)

`src/scietex/hal/signal_generator/transport/protocol.py` defines the contract:

```python
class ScpiTransport(Protocol):
    async def open(self) -> None: ...   # idempotent while already open
    async def write(self, data: bytes) -> None: ...  # verbatim, incl. terminator
    async def read(self) -> bytes: ...  # exactly one response message
    async def close(self) -> None: ...  # safe to call more than once
```

A transport moves bytes, nothing else. It does not add terminators, pair
requests with responses, decode text, or read the error queue.

## `ScpiClient`

`src/scietex/hal/signal_generator/transport/scpi.py` wraps a transport and owns
every SCPI semantic:

- **One `asyncio.Lock`.** VXI-11 and sockets are strictly request/response; two
  interleaved tasks would read each other's replies. Every write/read pair holds
  the lock.
- **`\n` terminator.** Appends `\n` to every command and strips `\r\n` from every
  response.
- **`:SYST:ERR?` checking.** With `check_errors=True`, `write()` polls the error
  queue under the same lock and raises `ScpiCommandError` naming the command.
- Typed helpers `query_float`, `query_int`, `query_bool`, plus `drain_errors()`.
- Per-operation timeout: the awaited transport call is wrapped in
  `asyncio.wait_for`; a timeout or `OSError` becomes `TransportError`.

## Backends

| Backend | Class | Concurrency model | Notes |
| --- | --- | --- | --- |
| VXI-11 | `Vxi11Transport` | native async `scietex.vxi11` device, no thread hops | default; `device="inst0"` |
| Socket | `SocketTransport` | native asyncio streams | port 5025; future firmware only |
| VISA | `VisaTransport` | blocking `pyvisa` call per `asyncio.to_thread` hop | optional `[visa]` extra |

### VXI-11 native async backend

`Vxi11Transport` drives `scietex.vxi11` (v0.2+), a zero-dependency async
VXI-11 client whose `Vxi11Device` is async-native, so each `write`/`read` runs
directly on the event loop with no thread hand-off. Install with
`pip install 'scietex.hal.signal_generator[vxi11]'`.

- **Timeouts.** `command_timeout_s` (2 s by default) is passed to the
  `Vxi11Device` constructor as both `timeout` and `lock_timeout`; the client
  also wraps each operation in `asyncio.wait_for` with its own timeout.
- **Bytes are verbatim.** The backend appends no terminator: `write` sends
  exactly the bytes the client provides (`ScpiClient` appends `\n`), and
  `read` returns one response message.
- **Errors.** `OSError`, `asyncio.TimeoutError` and `scietex.vxi11.Vxi11Error`
  (including `RpcError` and `Vxi11DeviceError`) are translated to
  `TransportError`; an import failure surfaces as `ImportError` naming the
  `[vxi11]` extra.
- **Device name.** `Vxi11Transport(host, ..., device=...)` defaults to `inst0`.

### Socket backend

`SocketTransport` frames with `readuntil(b"\n")` and uses `asyncio.wait_for` for
connect, write, and read. It exists because the SCPI dialect is identical and a
raw socket is the cheapest transport to emulate. It is not the default: the
bench UTG4162A closes port 5025.

### VISA backend

`VisaTransport` drives `pyvisa` with `backend="@py"` by default, so neither
NI-VISA nor a vendor runtime is required. It sets `write_termination="\n"`,
`read_termination="\r\n"`, and converts the package timeout (seconds) to
pyvisa's milliseconds. Install with `pip install 'scietex.hal.signal_generator[visa]'`;
`VisaTransport.tcpip(host)` builds `TCPIP0::<host>::INSTR`.

## Factory

`open_transport(kind, host, *, port=5025, timeout=2.0, backend="@py")` builds an
**unopened** transport. Construction never touches the network, so a driver can
build its transport before an event loop is busy; the caller awaits `open()`.

| `kind` | Result |
| --- | --- |
| `"vxi11"` | `Vxi11Transport(host, command_timeout_s=timeout)` |
| `"socket"` | `SocketTransport(host, port=port, command_timeout_s=timeout)` |
| `"visa"` | `VisaTransport(host or TCPIP0::host::INSTR, ...)` |

An unknown `kind` raises `ValueError`. Importing the `transport` package never
imports an optional backend; `vxi11` and `pyvisa` load only when a transport is
opened.

## Failure symptoms

| Symptom | Cause |
| --- | --- |
| `TransportError` naming a timeout | instrument did not answer within the timeout |
| `ConnectionRefusedError` / `TransportError` on open | wrong host, or port 5025 on this firmware |
| `ScpiCommandError` code `-113` | a forbidden or misspelled command header |
| `ScpiCommandError` code `-101` | `=` or `,` used where a space belongs |
