# SPDX-License-Identifier: GPL-3.0-or-later
"""The virtual link and its controllers, as Bumble 0.0.238 runs them, also
on the older Bumble Ubuntu 26.04 has (0.0.225)."""
from __future__ import annotations

import asyncio

from bumble.controller import Controller
from bumble.core import PhysicalTransport
from bumble.link import LocalLink


class AddressedLink(LocalLink):
    """Bumble 0.0.237 and older give LE data the sending controller's random
    address as its source, so the data of a connection made from the public
    address (Android bonding from its identity address) finds no connection
    at the other end and is dropped. Here the source is the address the
    sender's side of that connection uses, as Bumble 0.0.238 routes it."""

    def send_acl_data(self, sender_controller, destination_address, transport, data):
        if transport == PhysicalTransport.LE:
            connection = sender_controller.le_connections.get(destination_address)
            destination = self.find_le_controller(destination_address)
            if connection is not None and destination is not None:
                asyncio.get_running_loop().call_soon(
                    destination.on_link_acl_data, connection.self_address, transport, data)
                return
        super().send_acl_data(sender_controller, destination_address, transport, data)


# Bumble 0.0.238 routes by connection and has no find_le_controller
Link = AddressedLink if hasattr(LocalLink, "find_le_controller") else LocalLink


class LinkController(Controller):
    """A controller on the link. Older Bumble keeps an LE connection after
    it ends, so the next connection to the same address fails ("already
    exists"); here it goes when it ends, as in later versions."""

    def on_le_disconnected(self, connection, reason) -> None:
        super().on_le_disconnected(connection, reason)
        if self.le_connections.get(connection.peer_address) is connection:
            del self.le_connections[connection.peer_address]
