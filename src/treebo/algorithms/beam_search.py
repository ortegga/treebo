# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from treebo.algorithms.algorithm import Algorithm, _branch_node, _init_worker
from itertools import chain
from functools import partial


class BeamSearch(Algorithm):
    """Expand one generation and retain a configured beam.

    The active level may be archived before or after pruning, depending on
    ``archive_branch``. Channeled variants apply the beam independently per
    channel rather than globally.
    """

    def __init__(self,
                 br: int = 1,
                 be: int = 1,
                 archive_levels: bool = False,
                 archive_branch: bool = False,
                 archive_batchsize: int = None,
                 nproc: int = 1,
                 chunksize: int = 1):
        """Configure branching, beam width, archiving, and parallelism.

        Args:
            br: Branching factor passed to each node.
            be: Maximum number of nodes retained after each level.
            archive_levels: Whether to retain archive contents across levels.
            archive_branch: Whether to archive the generated branch before
                pruning instead of the pruned level.
            archive_batchsize: Size of batches to archive at a time, or ``None`` for no batching, which might imply materialising into a list.
            nproc: Number of worker processes; ``1`` runs serially.
            chunksize: Multiprocessing work-item chunk size.
        """
        super().__init__(nproc=nproc, chunksize=chunksize)
        self.br = br
        self.be = be
        if archive_branch and not archive_levels:
            raise NotImplementedError("Archiving only the branch without retaining the archive across levels is not yet implemented.")
        self.clear_archive = not archive_levels
        self.archive_branch = archive_branch
        self.archive_batchsize = archive_batchsize

    def grow(self,
             tree,
             depth=None,
             initial_depth=0):
        """Grow a tree through successive beam-search levels.

        Args:
            tree: Tree to mutate.
            depth: Number of levels to grow, or ``None`` until exhausted.
            initial_depth: Starting depth counter for callbacks.

        Returns:
            The mutated tree.
        """
        
        dep = initial_depth

        def growing():
            return bool(tree.nodes) and (depth is None or dep < depth)
        
        if self._nproc > 1:
            from multiprocessing import Pool
            with Pool(processes=self._nproc, 
                      initializer=_init_worker, 
                      initargs=(tree.comparison,)) as p:
                while growing():
                    self._grow_one_depth(tree, pool=p)
                    dep += 1
                    if self._callback:
                        self._callback(tree, dep)
        else:
            while growing():
                self._grow_one_depth(tree, pool=None)
                dep += 1
                if self._callback:
                    self._callback(tree, dep)
        return tree

    def _get_level(self, tree):
        """Return the current active level of the tree.

        Args:
            tree: Tree to query.

        Returns:
            The active nodes.
        """
        # swap active and next-level nodes to avoid copying the entire tree
        level = tree.Nodes()
        tree.nodes, level = level, tree.nodes
        return level, tree
    
    def branch(self, tree, pool=None):
        """Replace active nodes with their children.

        Args:
            tree: Tree to mutate.
            pool: Optional multiprocessing pool.
        """
        _branch_func = partial(_branch_node, br=self.br)
        level, tree = self._get_level(tree)
        # branch
        if pool is None or self._chunksize < 1:  
            # TODO: or len(tree.nodes) < self._chunksize
            branched = map(_branch_func, level) # setter of the property takes iterable
        else:
            branched = pool.imap_unordered(func=_branch_func,
                                           iterable=level,
                                           chunksize=self._chunksize)
        # add or add_and_archive the branched nodes (iterable assumed), by batches if needed
        branched = chain.from_iterable(branched)
        if self.archive_branch:
            tree.add_and_archive_nodes(branched, batchsize=self.archive_batchsize)
        else:
            tree.add_nodes(branched)

    def _beam(self, tree, pool=None):
        # NB: always prune sequentially
        tree.prune(self.be)
    
    def beam(self, tree, pool=None):
        """Prune the active tree to the configured beam width.

        Args:
            tree: Tree to mutate.
            pool: Optional multiprocessing pool.
        """
        self._beam(tree, pool=pool)
        if not self.archive_branch and tree.nodes:
            tree.archive_tree(clear=self.clear_archive, batchsize=self.archive_batchsize)   # Likely duplicates in LowMem and LRTS

    def _grow_one_depth(self, tree, pool=None):
        self.branch(tree, pool=pool)
        self.beam(tree, pool=pool)


class BeamSearchLowMem(BeamSearch):
    """Beam search variant that branches incrementally to limit memory."""
    def __init__(self,
                 br: int = 1,
                 be: int = 1,
                 be_max: int = 1,
                 archive_levels: bool = False,
                 archive_branch: bool = False,
                 archive_batchsize: int = None,
                 nproc: int = 1,
                 chunksize: int = 1,
                 batchsize: int = None):
        """Configure low-memory branching and intermediate beam limits.

        Args:
            br: Branching factor passed to each node.
            be: Maximum number of nodes retained when pruning.
            be_max: Temporary tree size at which intermediate pruning starts.
            archive_levels: Whether to retain archive contents across levels.
            archive_branch: Whether to archive before intermediate pruning.
            archive_batchsize: Size of batches to archive at a time, or ``None`` for no batching, which might imply materialising into a list.
            nproc: Number of worker processes; ``1`` runs serially.
            chunksize: Multiprocessing work-item chunk size.
            batchsize: Nodes expanded per multiprocessing batch, or ``None``
                to derive it from ``nproc`` and ``chunksize``.
        """
        super().__init__(br=br,
                         be=be,
                         archive_levels=archive_levels, 
                         archive_branch=archive_branch,
                         archive_batchsize=archive_batchsize,
                         nproc=nproc,
                         chunksize=chunksize)
        self.be_max = be_max
        self._batchsize = batchsize if batchsize is not None else nproc * (chunksize or 1)
        if self._batchsize < 1:
            raise ValueError("Batch size must be positive, got {}".format(self._batchsize))
    
    def branch(self, tree, pool=None):
        """Expand nodes incrementally while applying intermediate pruning.

        Args:
            tree: Tree to mutate.
            pool: Optional multiprocessing pool.
        """
        _branch_func = partial(_branch_node, br=self.br)
        level, tree = self._get_level(tree)
        while level:
            batch = [level.pop() for _ in range(min(len(level), self._batchsize))]
            # branch a batch of nodes, potentially in parallel
            if pool is None or self._chunksize < 1 or len(batch) <= self._chunksize:
                branched = map(_branch_func, batch)
            else:                
                branched = pool.imap_unordered(func=_branch_func, 
                                               iterable=batch,
                                               chunksize=self._chunksize)
            branched = chain.from_iterable(branched)
            # add or add_and_archive the branched nodes (iterable assumed), by batches if needed
            if self.archive_branch:
                tree.add_and_archive_nodes(branched, batchsize=self.archive_batchsize)
            else:
                tree.add_nodes(branched)
            
            # prune only if the tree is too large
            if len(tree.nodes) > self.be_max:
                self._beam(tree, pool=None) 

class ChanneledBeamMixin:
    """Mixin that beams independently within temporary channels."""
    def __init__(self,
                 channel_idx: str = "channel",
                 **kwargs):
        """Configure the field used for temporary channeling.

        Args:
            channel_idx: Node field used as the channel key.
            **kwargs: Arguments forwarded to the concrete search class.
        """
        super().__init__(**kwargs)
        self.channel_idx = channel_idx

    def _beam(self, tree, pool=None):
        # NB: channeling is only done before beaming to avoid interference with hash-indexed buckets.
        tree.channel(channel_idx=self.channel_idx)
        super()._beam(tree, pool=pool)
        tree.unchannel()


class ChanneledBeamSearch(ChanneledBeamMixin, BeamSearch):
    """Beam search with per-channel beam widths."""
    def __init__(self,
                 br: int|dict[str, int] = 1,
                 be: int|dict[str, int] = 1,
                 channel_idx: str = "channel",
                 archive_levels: bool = False,
                 archive_branch: bool = False,
                 archive_batchsize: int = None,
                 nproc: int = 1,
                 chunksize: int = 1):
        """Configure channel-local beam search.

        Args:
            br: Branching factor passed to each node.
            be: Maximum nodes retained per channel.
            channel_idx: Node field used as the channel key.
            archive_levels: Whether to retain archive contents across levels.
            archive_branch: Whether to archive before channel pruning.
            archive_batchsize: Size of batches to archive at a time, or ``None`` for no batching, which might imply materialising into a list.
            nproc: Number of worker processes.
            chunksize: Multiprocessing work-item chunk size.
        """
        super().__init__(br=br,
                         be=be,
                         channel_idx=channel_idx,
                         archive_levels=archive_levels, 
                         archive_branch=archive_branch,
                         archive_batchsize=archive_batchsize,
                         nproc=nproc,
                         chunksize=chunksize)


class ChanneledBeamSearchLowMem(ChanneledBeamMixin, BeamSearchLowMem):
    """Low-memory beam search with per-channel pruning."""
    def __init__(self,
                 br: int|dict[str, int] = 1,
                 be: int|dict[str, int] = 1,
                 be_max: int = 1,
                 channel_idx: str = "channel",
                 archive_levels: bool = False,
                 archive_branch: bool = False,
                 archive_batchsize: int = None,
                 nproc: int = 1,
                 chunksize: int = 1,
                 batchsize: int = None):
        """Configure low-memory channel-local beam search.

        Args:
            br: Branching factor passed to each node.
            be: Maximum nodes retained per channel.
            be_max: Temporary tree size at which intermediate pruning starts.
            channel_idx: Node field used as the channel key.
            archive_levels: Whether to retain archive contents across levels.
            archive_branch: Whether to archive before channel pruning.
            archive_batchsize: Size of batches to archive at a time, or ``None`` for no batching, which might imply materialising into a list.
            nproc: Number of worker processes.
            chunksize: Multiprocessing work-item chunk size.
            batchsize: Nodes expanded per multiprocessing batch, or ``None``
                to derive it automatically.
        """
        super().__init__(br=br,
                         be=be,
                         be_max=be_max,
                         channel_idx=channel_idx,
                         archive_levels=archive_levels, 
                         archive_branch=archive_branch,
                         archive_batchsize=archive_batchsize,
                         nproc=nproc,
                         chunksize=chunksize,
                         batchsize=batchsize)
        if isinstance(be_max, dict):
            raise NotImplementedError("Different be_max per channel not implemented for efficiency reasons.")
