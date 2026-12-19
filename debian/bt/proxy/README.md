# waydroid-bt-proxy

Bluetooth for Android in Waydroid **next to** the host's, on one radio.

Without it, Android in Waydroid either has no Bluetooth or takes the host's
controller away (the host's headphones, keyboard and mouse disconnect while
Android has it). With it, the host keeps the controller and Android gets an
emulated one whose devices are the host's:

- Android's Bluetooth HAL gets one end of a socket pair (from
  `waydroid-bt-broker`, shared mode) instead of the real controller.
- `waydroid-bt-proxy` holds the other end: a [Bumble](https://github.com/google/bumble)
  controller on a virtual link. Every device the host's BlueZ knows is on
  that link as a Bumble device with its address, advertising what BlueZ last
  saw from it.
- When Android connects to one, the connection waits until BlueZ has
  connected the real device and resolved its services. The proxy then
  serves that GATT database; reads, writes, descriptors and notifications go
  through BlueZ's D-Bus API (`org.bluez`). Android scanning runs BlueZ
  discovery.
- Pairing has two halves. Android pairs with the proxy without input or
  output (just works), and the proxy accepts once the host has paired with
  the real device (`org.bluez.Device1.Pair`). Whatever the real device wants
  asked of the user (a passkey, a confirmation), the host's own Bluetooth
  agent asks. The keys Android gets are the proxy's; they are kept
  (`--state`), so a bond outlives the proxy. An attribute the real device
  protects makes BlueZ answer "Not paired"; Android gets insufficient
  authentication, pairs, and reads again.
- BlueZ's other GATT errors reach Android as the ATT errors they stand for.
- Audio stays with the host: Waydroid's sound already plays through the
  host's audio server, so a headset connected on the host carries it.

Supported: LE scan, connect, GATT client and pairing. Not supported: classic
(SDP, RFCOMM, L2CAP) and LE peripheral roles.

Limits of pairing as it is: Android waits 30 s for its pairing request, so a
host pairing that needs longer (the user is still typing a passkey) fails on
Android's side and succeeds on its next attempt; and Android cannot tell an
authenticated bond from an unauthenticated one, its own with the proxy being
just works.

## Run

    waydroid-bt-proxy --fd N [--index I] [--state DIR] [--bus ADDRESS] [--debug]

Started by `waydroid-bt-broker` (in the waydroid package) for each Android
Bluetooth session, as the user `waydroid-bt-proxy` and with
`/var/lib/waydroid/bluetooth` as its state directory (the keys of Android's
bonds, `keys.json`, for the owner only). Needs Python 3.11+, Bumble and its
dependencies (`python3-cryptography`, `python3-pyee`), and
`python3-dbus-fast`.

## Package

The waydroid source package builds `waydroid-bt-proxy` from this folder:
`/usr/libexec/waydroid-bt-proxy`, the proxy in `/usr/lib/waydroid-bt-proxy`
(a private directory, not a module for other programs) and the system user.
Bumble is Ubuntu's `python3-bumble`; `btproxy/link.py` gives a Bumble
older than 0.0.238 the virtual link of 0.0.238, which routes LE data by
connection and drops a connection when it ends. The build runs the tests
below (`nocheck` skips them); the LE and pairing tests are also
autopkgtests.

## Tests

No radio needed; a private `dbus-daemon` with a mock BlueZ. From this folder:

    python3 tests/test_le.py
    python3 tests/test_pairing.py
    python3 tests/test_broker.py ../waydroid-bt-broker

They need Bumble 0.0.225, dbus-fast 4.0.0, pyee 13.0.0 and cryptography
46.0.5 (the versions Ubuntu 26.04 has) or later.

## License

GPL-3.0-or-later (debian/copyright). Bumble is Apache-2.0.
