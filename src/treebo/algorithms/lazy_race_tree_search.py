# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import numpy as np
from treebo.algorithms.algorithm import (
    _branch_node,
    _parallel_beam_slot,
    _parallel_beam_slot_channels,
    _beam_slot_channels,
    _slot_to_beam,
    _slot_channels_to_beam
)
from treebo.algorithms.beam_search import BeamSearch, ChanneledBeamMixin
from itertools import chain
from functools import partial
from pygmo import fast_non_dominated_sorting
from random import choice


class LazyRaceTreeSearch(BeamSearch):
    """Expand one selected slot at a time.

    The minimum slot key is selected by default. With ``multi_index=True``,
    selection is random among slots on the first non-dominated front.
    """

    def __init__(self,
                 br: int = 1,
                 be: int = 1,
                 slot_idx: str = 'lazy_slot',
                 archive_levels: bool = True,
                 archive_branch: bool = False,
                 archive_batchsize: int = None,
                 multi_index: bool = False,
                 nproc: int = 1,
                 chunksize: int = 1,
                 beam_chunksize: int = 1    
                 ):
        """Configure branching, slot selection, archiving, and parallelism.

        Args:
            br: Branching factor passed to each node.
            be: Maximum nodes retained per slot after pruning.
            slot_idx: Node field used as the slot key.
            archive_levels: Whether to retain archive contents across levels.
            archive_branch: Whether to archive the expanded branch.
            archive_batchsize: Size of batches to archive at a time, or ``None`` for no batching.
            multi_index: Whether to select randomly among non-dominated slot
                keys instead of selecting the minimum key.
            nproc: Number of worker processes.
            chunksize: Multiprocessing work-item chunk size.
            beam_chunksize: Chunk size for beam operations. Set to 0 for
                sequential pruning and parallel branching.
        """
        super().__init__(br=br,
                         be=be,
                         archive_levels=archive_levels,
                         archive_branch=archive_branch,
                         archive_batchsize=archive_batchsize,
                         nproc=nproc,
                         chunksize=chunksize)
    
        self.__multi_index = multi_index
        self.slot_idx = slot_idx
        self._beam_chunksize = beam_chunksize
    
    def select_active_slot(self, slotted_tree):
        """Select the next slot, optionally using multi-objective ranking.

        Args:
            slotted_tree: Tree whose node container is slot-indexed.

        Returns:
            The selected slot key.
        """
        indices_tree = list(slotted_tree.nodes.keys())
        if self.__multi_index and len(indices_tree) > 1:
            indices_array = np.array(indices_tree)
            non_dominated_pos, _, _, _ = fast_non_dominated_sorting(indices_array)
            return indices_tree[choice(non_dominated_pos[0])]
        else:
            return min(indices_tree)
    
    def grow(self,
             tree,
             *args,
             **kwargs):
        """Grow a tree while temporarily slotting it when necessary.

        Args:
            tree: Tree to mutate.
            *args: Arguments forwarded to beam search.
            **kwargs: Keyword arguments forwarded to beam search.

        Returns:
            The mutated tree.
        """
        unslotify = False
        if not tree.slotted:
            tree.slotify(self.slot_idx)
            unslotify = True
        tree = super().grow(tree, *args, **kwargs)
        if unslotify:
            tree.unslotify()
        return tree

    def _get_level(self, slotted_tree):
        """Get the current level of the tree, slotting it if necessary.

        Args:
            tree: Tree to mutate.

        Returns:
            The current level of the tree.
        """
        idx_active_slot = self.select_active_slot(slotted_tree)
        active_slot = slotted_tree.nodes.pop(idx_active_slot)
        return active_slot, slotted_tree
            
    # worker pruning one slot popped by _beam_job
    _beam_worker = staticmethod(_parallel_beam_slot)

    def _beam_slot(self, slotted_tree, key):
        """Prune one slot to the configured beam width.

        Args:
            slotted_tree: Slotted tree to mutate.
            key: Key of the slot to prune.
        """
        slotted_tree.nodes[key].prune(self.be)

    def _beam_job(self, slotted_tree, key):
        """Pop one slot from the tree and wrap it as a ``_beam_worker`` job."""
        return key, slotted_tree.nodes.pop(key), self.be

    def _beam_slot_keys(self, slotted_tree, slot_keys, pool=None):
        """Prune the given slots, in worker processes when there are more than ``beam_chunksize``.

        Args:
            slotted_tree: Slotted tree to mutate.
            slot_keys: Keys of the slots to prune.
            pool: Optional multiprocessing pool.
        """
        if not slot_keys:
            return
        if pool is None or self._beam_chunksize < 1 or len(slot_keys) <= self._beam_chunksize:
            for key in slot_keys:
                self._beam_slot(slotted_tree, key)
        else:
            # NB: this parallelisation method is not python-id-safe, use uuid or count_and_tag.
            jobs = [self._beam_job(slotted_tree, key) for key in slot_keys]
            new_items = pool.imap_unordered(func=self._beam_worker,
                                            iterable=jobs,
                                            chunksize=self._beam_chunksize)
            for key, slot in new_items:
                slotted_tree.nodes[key] = slot

    def _beam(self, slotted_tree, pool=None):
        if pool is None or self._beam_chunksize < 1:
            slotted_tree.prune_slots(self.be)
            return
        job_keys = [key for key, slot in slotted_tree.nodes.items() if _slot_to_beam(slot, self.be)]
        self._beam_slot_keys(slotted_tree, job_keys, pool=pool)


class LazyRaceTreeSearchLowMem(LazyRaceTreeSearch):
    """Lazy race search variant with incremental low-memory pruning."""
    def __init__(self,
                 br: int = 1,
                 be: int = 1,
                 be_max: int = 1,
                 slot_idx: str = 'lazy_slot',
                 archive_levels: bool = True,
                 archive_branch: bool = False,
                 archive_batchsize: int = None,
                 multi_index: bool = False,
                 nproc: int = 1,
                 chunksize: int = 1,
                 batchsize: int = None,
                 beam_chunksize: int = 1):
        """Configure slot-local beam limits and batching.

        Args:
            br: Branching factor passed to each node.
            be: Maximum nodes retained per slot.
            be_max: Slot size at which intermediate pruning starts.
            slot_idx: Node field used as the slot key.
            archive_levels: Whether to retain archive contents across levels.
            archive_branch: Whether to archive expanded slot contents.
            archive_batchsize: Size of batches to archive at a time, or ``None`` for no batching.
            multi_index: Whether to use non-dominated slot selection.
            nproc: Number of worker processes.
            chunksize: Multiprocessing work-item chunk size.
            batchsize: Nodes expanded per multiprocessing batch, or ``None``
                to derive it automatically.
            beam_chunksize: Chunk size for beam operations. Set to 0 for
                sequential pruning and parallel branching.
        """
        super().__init__(br=br,
                         be=be,
                         slot_idx=slot_idx,
                         archive_levels=archive_levels,
                         archive_branch=archive_branch,
                         archive_batchsize=archive_batchsize,
                         multi_index=multi_index,
                         nproc=nproc,
                         chunksize=chunksize,
                         beam_chunksize=beam_chunksize)
        self.be_max = be_max
        self._batchsize = batchsize if batchsize is not None else nproc * (chunksize or 1)
        if self._batchsize < 1:
            raise ValueError("Batch size must be positive, got {}".format(self._batchsize))

    def _beam_slots(self, slotted_tree, pool=None):
        """Prune slots that have reached the intermediate beam threshold.

        Args:
            slotted_tree: Slotted tree to mutate.
            pool: Optional multiprocessing pool.
        """
        slot_keys = [key for key, slot in slotted_tree.nodes.items() if len(slot) > self.be_max]
        self._beam_slot_keys(slotted_tree, slot_keys, pool=pool)

    def branch(self, slotted_tree, pool=None):
        _branch_func = partial(_branch_node, br=self.br)
        active_slot, slotted_tree = self._get_level(slotted_tree)
        while active_slot:
            batch = [active_slot.pop() for _ in range(min(len(active_slot), self._batchsize))]
            if  pool is None or self._chunksize < 1 or len(batch) <= self._chunksize:
                branched = map(_branch_func, batch)
            else:
                branched = pool.imap_unordered(func=_branch_func,
                                               iterable=batch,
                                               chunksize=self._chunksize)
            
            branched = chain.from_iterable(branched)
            if self.archive_branch:
                slotted_tree.add_and_archive_nodes(branched, batchsize=self.archive_batchsize)
            else:
                slotted_tree.add_nodes(branched)
                
            self._beam_slots(slotted_tree, pool=pool)


class ChanneledLazyRaceMixin(ChanneledBeamMixin):
    """Mixin pruning each channel independently inside the slots that need it.

    The tree is never channeled as a whole: only a slot holding a channel above
    its beam width is channeled, pruned per channel and rebuilt as a plain slot.
    With parallel beaming, each such slot is channeled in its worker process.
    """
    _beam_worker = staticmethod(_parallel_beam_slot_channels)

    def grow(self, tree, *args, **kwargs):
        if tree.channeled:
            raise ValueError('Channeled lazy race searches channel the slots that need pruning themselves, the tree must not be channeled.')
        return super().grow(tree, *args, **kwargs)

    def _slot_to_beam(self, slot):
        """Return whether any channel of ``slot`` exceeds its beam width."""
        return _slot_channels_to_beam(slot, self.channel_idx, self.be)

    def _beam_slot(self, slotted_tree, key):
        slotted_tree.nodes[key] = _beam_slot_channels(slotted_tree.nodes[key],
                                                      slotted_tree.unslottedNodes,
                                                      self.channel_idx,
                                                      self.be)

    def _beam_job(self, slotted_tree, key):
        return (key,
                slotted_tree.nodes.pop(key),
                slotted_tree.unslottedNodes,
                self.channel_idx,
                self.be)

    def _beam(self, slotted_tree, pool=None):
        slot_keys = [key for key, slot in slotted_tree.nodes.items() if self._slot_to_beam(slot)]
        self._beam_slot_keys(slotted_tree, slot_keys, pool=pool)


class ChanneledLazyRaceTreeSearch(ChanneledLazyRaceMixin, LazyRaceTreeSearch):
    """Lazy race search with per-channel pruning inside each slot."""
    def __init__(self,
                 br: int|dict[str, int] = 1,
                 be: int|dict[str, int] = 1,
                 slot_idx: str = 'lazy_slot',
                 channel_idx: str = 'channel',
                 archive_levels: bool = True,
                 archive_branch: bool = False,
                 archive_batchsize: int = None,
                 multi_index: bool = False,
                 nproc: int = 1,
                 chunksize: int = 1,
                 beam_chunksize: int = 1):
        """Configure channel-local lazy race search.

        Args:
            br: Branching factor passed to each node.
            be: Maximum nodes retained per slot and channel.
            slot_idx: Node field used as the slot key.
            channel_idx: Node field used as the channel key.
            archive_levels: Whether to retain archive contents across levels.
            archive_branch: Whether to archive expanded branches.
            multi_index: Whether to use non-dominated slot selection.
            archive_batchsize: Size of batches to archive at a time, or ``None`` for no batching.
            nproc: Number of worker processes.
            chunksize: Multiprocessing work-item chunk size.
            beam_chunksize: Chunk size for beam operations.
        """
        super().__init__(br=br,
                         be=be,
                         slot_idx=slot_idx,
                         channel_idx=channel_idx,
                         archive_levels=archive_levels,
                         archive_branch=archive_branch,
                         archive_batchsize=archive_batchsize,
                         multi_index=multi_index,
                         nproc=nproc,
                         chunksize=chunksize,
                         beam_chunksize=beam_chunksize)


class ChanneledLazyRaceTreeSearchLowMem(ChanneledLazyRaceMixin, LazyRaceTreeSearchLowMem):
    """Low-memory lazy race search with channel-local pruning."""
    def __init__(self,
                 br: int|dict[str, int] = 1,
                 be: int|dict[str, int] = 1,
                 be_max: int = 1,
                 slot_idx: str = 'lazy_slot',
                 channel_idx: str = 'channel',
                 archive_levels: bool = True,
                 archive_branch: bool = False,
                 archive_batchsize: int = None,
                 multi_index: bool = False,
                 nproc: int = 1,
                 chunksize: int = 1,
                 batchsize: int = None,
                 beam_chunksize: int = 1):
        """Configure low-memory channel-local lazy race search.

        Args:
            br: Branching factor passed to each node.
            be: Maximum nodes retained per slot and channel.
            be_max: Slot size at which intermediate pruning starts.
            slot_idx: Node field used as the slot key.
            channel_idx: Node field used as the channel key.
            archive_levels: Whether to retain archive contents across levels.
            archive_branch: Whether to archive expanded branches.
            archive_batchsize: Size of batches to archive at a time, or ``None`` for no batching.
            multi_index: Whether to use non-dominated slot selection.
            nproc: Number of worker processes.
            chunksize: Multiprocessing work-item chunk size.
            batchsize: Nodes expanded per multiprocessing batch, or ``None``
                to derive it automatically.
            beam_chunksize: Chunk size for beam operations.
        """
        super().__init__(br=br,
                         be=be,
                         be_max=be_max,
                         slot_idx=slot_idx,
                         channel_idx=channel_idx,
                         archive_levels=archive_levels,
                         archive_branch=archive_branch,
                         archive_batchsize=archive_batchsize,
                         multi_index=multi_index,
                         nproc=nproc,
                         chunksize=chunksize,
                         batchsize=batchsize,
                         beam_chunksize=beam_chunksize)
