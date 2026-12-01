# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from collections import Counter
from typing import Callable
from treebo.tree import Tree
from treebo.containers.base import NodeContainer
from treebo.containers.node_dict import NodeDict
from treebo.comparison.abstract import AbstractComparison

class Algorithm:
    """Base class for algorithms that mutate and return a search tree."""

    def __init__(self, 
                 nproc: int = 1, 
                 chunksize: int = None):
        """Configure optional multiprocessing parameters.

        Args:
            nproc: Number of worker processes.
            chunksize: Work-item chunk size for multiprocessing iterators.
        """
        self._callback = None
        self._nproc = nproc
        self._chunksize = chunksize
        
    def grow(self, tree: "Tree", 
             *args, 
             **kwargs) -> "Tree":
        """
        Grow the tree to a specified depth or until no more nodes are available.

        Args:
            tree: Tree to mutate.
            *args: Algorithm-specific positional arguments.
            **kwargs: Algorithm-specific keyword arguments.

        Returns:
            The mutated tree.

        Raises:
            NotImplementedError: Always, in the base class.
        """
        raise NotImplementedError("The grow method must be implemented in subclasses.")

    def set_callback(self, callback: Callable = None):
        """Set a callback invoked after an iteration or search level.

        Args:
            callback: Callable receiving the tree and iteration or level
                number, or ``None`` to disable callbacks.
        """
        self._callback = callback

## parallelisation helpers
def _branch_node(n, br:int=None):
    """Return the children produced by one node.

    Args:
        n: Node to branch.
        br: Requested branching factor.

    Returns:
        The child nodes returned by ``n.branch(br)``.
    """
    return n.branch(br)

def _parallel_beam_slot(job):
    """Prune one plain slot in a worker and return it for replacement."""
    key, slot, beam_width = job
    slot.prune(beam_width)
    return key, slot

def _slot_to_beam(slot, beam_width:int):
    """Decide whether to submit one plain slot to beam in a worker."""
    return len(slot) > beam_width

def _channel_width(beam_width, channel_key):
    """Return the beam width of one channel, ``beam_width[None]`` or 0 being the default for unlisted channels."""
    if isinstance(beam_width, dict):
        return beam_width.get(channel_key, beam_width.get(None, 0))
    return beam_width

def _slot_channels_to_beam(slot, channel_idx: str, beam_width):
    """Decide whether any channel of one unchanneled slot holds more nodes than its beam width."""
    if isinstance(beam_width, dict):
        min_width = min(beam_width.values()) if None in beam_width else 0
    else:
        min_width = beam_width
    if len(slot) <= min_width:
        return False
    counts = Counter(node[channel_idx] for node in slot)
    return any(count > _channel_width(beam_width, key) for key, count in counts.items())

def _beam_slot_channels(slot, slot_ctor, channel_idx: str, beam_width):
    """Channel one slot, prune each channel to its beam width and return the slot rebuilt with ``slot_ctor``."""
    channeled = NodeDict(nodes=slot, subclass=slot_ctor, index_key=channel_idx)
    channeled.prune_values(beam_width)
    return slot_ctor(channeled)

def _parallel_beam_slot_channels(job):
    """Channel, prune and unchannel one slot in a worker and return it for replacement."""
    key, slot, slot_ctor, channel_idx, beam_width = job
    return key, _beam_slot_channels(slot, slot_ctor, channel_idx, beam_width)

def _init_worker(comparison: AbstractComparison | type[AbstractComparison]):
    """Initialize a worker process with a comparison object."""
    NodeContainer.set_comparison(comparison)