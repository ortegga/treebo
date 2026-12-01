# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from dataclasses import dataclass
from typing import Iterable, Union
from itertools import batched

from treebo.node import Node, FITNESS
from treebo.containers.base import NodeContainer
from treebo.comparison.abstract import AbstractComparison
from treebo.containers.node_list import NodeList
from treebo.containers.node_set import NodeSet
from treebo.containers.node_dict import NodeDict
from treebo.containers.archive import Archive, ConditionalArchive
from treebo.comparison.comparison import Comparison
from treebo.containers.multi_hashed import MultiHashed


@dataclass(frozen=True)
class ArchiveSlotConstructor:
    """Pickle-safe constructor for a bounded archive bucket."""
    nodes_ctor: object
    arch_size: int
    arch_key: str

    def __call__(self, new_nodes=None):
        return Archive(nodes=self.nodes_ctor(new_nodes or []),
                       arch_size=self.arch_size,
                       arch_key=self.arch_key)


@dataclass(frozen=True)
class NodeDictConstructor:
    """Pickle-safe constructor for a NodeDict container."""
    subclass: object
    index_key: str

    def __call__(self, new_nodes=None):
        return NodeDict(nodes=new_nodes,
                        subclass=self.subclass,
                        index_key=self.index_key)


@dataclass(frozen=True)
class MultiHashedConstructor:
    """Pickle-safe constructor for a configured MultiHashed container."""
    hash_idx: object
    hash_size: object
    hash_comp_key: object

    def __call__(self, new_nodes=None):
        return MultiHashed(nodes=new_nodes or [],
                           hash_idx=self.hash_idx,
                           hash_size=self.hash_size,
                           hash_comp_key=self.hash_comp_key,
                           restitution=True,
                           displacement=True,
                           add_sorted=False,
                           add_shuffled=False)


@dataclass(frozen=True)
class TreeStorage:
    """Immutable configuration describing tree and archive containers."""
    # hashing
    hash_idx: str = None
    hash_comp_key: str = None
    hash_size: int = 1
    multi_hash: bool = False  # NB: experimental
    # pre-slotifying
    slot_idx: str = None
    # ignore fields for archive creation e.g. to rely on initial archive
    no_archive: bool = False
    # avoid archiving duplicates, disable for efficiency in specific cases (plain BeamSearch, MO or size-1 hashed tree, etc.)
    set_archive: bool = True
    # tree counts and tags added nodes for identity tracking and workload metrics
    count_and_tag: bool = True  # NB: must be True for set_archive to be effective with parallel beaming in LRTS (unless archiving at branch level and/or nodes id-taged otherwise)
    node_count_init: int = 0    # initial node count for trees that are counting and tagging nodes
    # archiving
    archive_key: str = None
    archive_size: int = 1
    archive_condition: str = None
    # archive hashing
    archive_hash_idx: str = None
    archive_hash_comp_key: str = None
    archive_hash_size: int = 1
    archive_multi_hash: bool = False  # NB: experimental
    
class Tree:
    """Mutable search tree with optional hashing, slots, channels, and archive."""

    def __init__(self,
                 nodes: Iterable[Node] = None,
                 storage: TreeStorage = None,
                 comparison: AbstractComparison = None,
                 initial_archive: Union[Archive, Iterable[Node]] = None,
                 archive_nodes: bool = False,
                 add_nodes: bool = False,
                 **storage_kwargs):
        """Create a tree and its configured node containers.

        Args:
            nodes: Initial nodes.
            storage: Container configuration. If omitted, ``storage_kwargs``
                are passed to :class:`TreeStorage`.
            comparison: Comparison implementation used by all containers.
            initial_archive: Initial archive contents as an iterable. When
                ``no_archive=True``, an :class:`Archive` instance may instead
                be supplied directly.
            archive_nodes: Archive initial nodes immediately after creation.
            add_nodes: Add initial nodes to the tree immediately after creation 
               (i.e. retag them instead of just loading them with old ids).
            **storage_kwargs: Keyword arguments for :class:`TreeStorage`.
        """
        
        if comparison is not None:
            NodeContainer.set_comparison(comparison)
            self._comparison = comparison
        else:
            NodeContainer.set_comparison(Comparison.DEFAULT_COMPARISON)
            self._comparison = Comparison.DEFAULT_COMPARISON
        
        if storage is None:
            self._storage = TreeStorage(**storage_kwargs)
        else:
            self._storage = storage

        # Node counting and tagging
        self.__node_count = None
        self.__count_and_tag = False
        if self._storage.count_and_tag:
            self.__node_count = int(self._storage.node_count_init or 0)
            self.__count_and_tag = True

        # Nodes constructor
        if self._storage.hash_idx is not None:
            if self._storage.multi_hash:
                nodes_ctor = MultiHashedConstructor(
                    hash_idx=self._storage.hash_idx,
                    hash_size=self._storage.hash_size,
                    hash_comp_key=self._storage.hash_comp_key or FITNESS,
                )
            else:
                hash_slot_ctor = ArchiveSlotConstructor(
                    nodes_ctor=NodeList,
                    arch_size=self._storage.hash_size,
                    arch_key=self._storage.hash_comp_key or FITNESS,
                )
                nodes_ctor = NodeDictConstructor(
                    subclass=hash_slot_ctor,
                    index_key=self._storage.hash_idx,
                )
            self._hashed = True
        else:
            nodes_ctor = NodeList
            self._hashed = False
        self.Nodes = nodes_ctor
        
        # archive creation
        if self._storage.archive_key is None:
            self._archive_key = FITNESS
        else:
            self._archive_key = self._storage.archive_key
        self._archive = None
        if self._storage.no_archive:
            if isinstance(initial_archive, Archive): # TODO: refactor with a custom storage option to override archive/nodes
                self._archive = initial_archive
        elif self._storage.archive_size >= 0:
            ArchiveNodes = NodeSet if self._storage.set_archive else NodeList
            if self._storage.archive_hash_idx is not None:
                if self._storage.archive_multi_hash:
                    archive_container_ctor = MultiHashedConstructor(
                        hash_idx=self._storage.archive_hash_idx,
                        hash_size=self._storage.archive_hash_size,
                        hash_comp_key=self._storage.archive_hash_comp_key or self._archive_key,
                    )
                else:
                    archive_hash_slot_ctor = ArchiveSlotConstructor(
                        nodes_ctor=ArchiveNodes,
                        arch_size=self._storage.archive_hash_size,
                        arch_key=(self._storage.archive_hash_comp_key
                                  if self._storage.archive_hash_comp_key is not None
                                  else self._archive_key),
                    )
                    archive_container_ctor = NodeDictConstructor(
                        subclass=archive_hash_slot_ctor,
                        index_key=self._storage.archive_hash_idx,
                    )
                    self._hashed_archive = True
            else:
                archive_container_ctor = ArchiveNodes
                self._hashed_archive = False
                
            _archive_container = archive_container_ctor(initial_archive or [])
            
            if self._storage.archive_condition is not None:
                self._archive = ConditionalArchive(nodes=_archive_container,
                                                   arch_size=self._storage.archive_size,
                                                   arch_key=self._archive_key,
                                                   condition=self._storage.archive_condition)
            else:
                self._archive = Archive(nodes=_archive_container,
                                        arch_size=self._storage.archive_size,
                                        arch_key=self._archive_key)
        self._archive_size = self._storage.archive_size
        self._archive_condition = self._storage.archive_condition

        # instantiate empty nodes
        self.__nodes = self.Nodes([])

        # channeling: no pre-channeling
        self._channeled = False
        self._channel_idx = None
        self.unchanneledNodes = None

        # pre-slotifying
        self._slotted = False
        self._slot_idx = None
        self.unslottedNodes = None
        if self._storage.slot_idx is not None:
            self.slotify(slot_idx=self._storage.slot_idx)
        
        # adding/loading and eventually archiving initial nodes
        if nodes:
            if add_nodes:
                if archive_nodes:
                    self.add_and_archive_nodes(nodes)
                else:
                    self.add_nodes(nodes)
            else:
                if archive_nodes:
                    if not isinstance(nodes, (list, tuple, NodeContainer)):
                        nodes = list(nodes)
                    self.archive_nodes(nodes)
                self.nodes = nodes
        # self._sorted = False # TODO: should be included as a so optimization ?
    
    @staticmethod
    def _ndict_ctor(subclass: NodeContainer, index_key: str):
        """Return a pickle-safe NodeDict constructor."""
        return NodeDictConstructor(subclass=subclass, index_key=index_key)

    def slotify(self, slot_idx: str = 'lazy_slot'):
        """Group nodes into slots indexed by ``slot_idx``.

        Args:
            slot_idx: Node field used as the slot key.

        Raises:
            ValueError: If the tree is already slotted.
            NotImplementedError: If the tree is channeled.
        """
        if self._slotted:
            raise ValueError('Trying to slotify a slotted tree.')
        else:
            if self._channeled:
                # TODO: could automatically unchannel but in intended usage you should not channel before slotifying, so may be safer this way. Review.
                raise NotImplementedError('Trying to slotify a channeled tree, which is purposefully unavailable. Must unchannel, slotify and rechannel.')
            else:
                self._slotify(slot_idx=slot_idx)
        
    def _slotify(self, slot_idx: str):
        self.unslottedNodes = self.Nodes
        self._slot_idx = slot_idx
        self.Nodes = self._ndict_ctor(subclass=self.unslottedNodes,
                                     index_key=self._slot_idx)
        self.nodes = self.nodes  # container setter
        self._slotted = True
        
    def unslotify(self):
        """Restore the un-slotted node container.

        Raises:
            ValueError: If the tree is not slotted.
            NotImplementedError: If the tree is channeled.
        """
        if self._slotted:
            if self._channeled:
                # NB: unslotifying would unchannel too
                raise NotImplementedError('Trying to unslotify a channeled tree, which is purposefully unavailable. Must unchannel, unslotify and rechannel.')
            else:
                self._unslotify()
        else:
            raise ValueError('Trying to unslotify an unslotted tree.')

    def _unslotify(self):
        # NB: would also unchannel
        self.Nodes, self.unslottedNodes = self.unslottedNodes, None
        self._slot_idx = None
        self.nodes = self.nodes  # container setter
        self._slotted = False

    def _channel(self, channel_idx: str):
        self.unchanneledNodes = self.Nodes
        self._channel_idx = channel_idx
        if self._slotted:
            # Nodes must build a dict {slot: {channel: NodeContainer}} with NodeContainer =  unslottedNodes
            channeledNodes = self._ndict_ctor(subclass=self.unslottedNodes,
                                             index_key=self._channel_idx)
            self.Nodes = self._ndict_ctor(subclass=channeledNodes,
                                         index_key=self._slot_idx)
            # NB: unchanneledNodes contains the slotted Nodes only for restitution
        else:
            # same logic as slotifying with NodeContainer = unchanneledNodes
            self.Nodes = self._ndict_ctor(subclass=self.unchanneledNodes,
                                         index_key=self._channel_idx)
        self.nodes = self.nodes  # container setter
        self._channeled = True

    def channel(self, channel_idx: str = "channel"):
        """Group nodes into channels indexed by ``channel_idx``.

        Args:
            channel_idx: Node field used as the channel key.

        Raises:
            ValueError: If the tree is already channeled.
        """
        if not self._channeled:
            self._channel(channel_idx=channel_idx)
        else:
            raise ValueError('Trying to channel a channeled tree.')

    def _unchannel(self):
        self.Nodes, self.unchanneledNodes = self.unchanneledNodes, None  # restores both an unslotted or slotted tree
        self._channel_idx = None
        self.nodes = self.nodes  # container setter
        self._channeled = False

    def unchannel(self):
        """Restore the un-channeled node container.

        Raises:
            ValueError: If the tree is not channeled.
        """
        if self._channeled:
            self._unchannel()
        else:
            raise ValueError('Trying to unchannel an unchanneled tree.')
        
    @property
    def archive_size(self):
        """Return the configured archive capacity, or ``None``."""
        return self.archive.arch_size if self.archive is not None else None
    
    @property
    def nodes(self):
        """Return the active node container."""
        return self.__nodes    
    
    @property
    def comparison(self):
        """Return the NodeContainer comparison implementation used by the tree."""
        return self._comparison
    
    @property
    def slotted(self):
        """Return whether nodes are currently grouped into slots."""
        return self._slotted

    @property
    def channeled(self):
        """Return whether nodes are currently grouped into channels."""
        return self._channeled

    @nodes.setter
    def nodes(self, nodes):
        """Replace active nodes with a newly constructed container.

        Args:
            nodes: Iterable of nodes for the active container.
        """
        self.__nodes = self.Nodes(nodes or [])
        # self._sorted = False
    
    @property
    def archive(self):
        """Return the archive container, or ``None`` when disabled."""
        return self._archive

    @property
    def node_count(self):
        """Return the number of nodes processed by the tree or None when the tree does not track node count."""
        return self.__node_count

    def add_nodes(self, nodes):
        """Append nodes to the active tree container.

        Args:
            nodes: Iterable of nodes to add.

        Returns:
            ``None``. The active container is mutated.
        """
        if self.__count_and_tag:
            self._add_and_tag_nodes(nodes)
        else:
            self.__nodes.add_nodes(nodes)
        # self._sorted = False
    
    def _add_and_tag_nodes(self, nodes: Iterable[Node]):
        """Append nodes to the active tree container.

        Args:
            nodes: Iterable of nodes to add.

        Returns:
            None. The active container is mutated.
        """
        def _iterate_and_tag_nodes(iterable):
            for node in iterable:
                node.id = self.__node_count
                self.__node_count += 1
                yield node
        self.__nodes.add_nodes(_iterate_and_tag_nodes(nodes))

    def _add_and_archive_node_list(self, node_list: list[Node] | tuple[Node, ...]):
        """Append nodes to the active tree container and archive them.

        Args:
            node_list: Iterable of nodes to add and archive.
        """
        self.add_nodes(node_list)
        self.archive_nodes(node_list)

    def _add_and_archive_nodes(self, nodes: Iterable[Node]):
        """Append nodes to the active tree container and archive them lazily (which implies adding node by node).

        Args:
            nodes: Iterable of nodes to add and archive.
        """
        if self.archive is None:
            self.add_nodes(nodes)
            return
        
        def _iterate_and_add_nodes(iterable):
            for node in iterable:
                self.add_nodes([node])
                yield node
        self.archive_nodes(_iterate_and_add_nodes(nodes))

    def add_and_archive_nodes(self, nodes: Iterable[Node], batchsize: int = None):
        """Append nodes to the active tree container and archive them.

        Args:
            nodes: Iterable of nodes to add and archive.
        """
        if not batchsize:
            if isinstance(nodes, (list, tuple)):
                self._add_and_archive_node_list(nodes)
            else:
                self._add_and_archive_nodes(nodes)
        else:
            for node_batch in batched(nodes, batchsize):
                self._add_and_archive_node_list(node_batch)

    def sort_nodes(self, key=None):
        """Sort active nodes by the supplied node field.

        Args:
            key: Node field or callable used for comparison.

        Returns:
            ``None``. The active container is mutated.
        """
        self.__nodes.sort_nodes(key)
        # self._sorted = True
    
    def pop_best(self, n=1, key=None):
        """Remove and return the best ``n`` active nodes.

        Args:
            n: Number of nodes to remove.
            key: Node field used for comparison.

        Returns:
            A list of removed nodes.
        """
        return self.nodes.pop_best(n=n, node_key=key)

    def prune(self, n, key=FITNESS):
        """Keep the best ``n`` nodes, respecting channel structure.

        Args:
            n: Maximum number of nodes to retain.
            key: Node field used for comparison.

        Raises:
            NotImplementedError: If the tree is both channeled and slotted.
        """
        if self._channeled:
            if self._slotted:
                # TODO: this is possible by unchanneling, unslotifying, rechanneling, pruning, unchanneling, reslotifying, rechanneling... but has no algorithmic usage yet.
                raise NotImplementedError('Pruning a channeled and slotted tree is not yet implemented. Must unchannel and prune, or unchannel, unslotify, rechannel and prune.')
            else:
                # must prune each channel separately
                self.__nodes.prune_values(n, key)
        else:
            # prune the entire tree
            self.__nodes.prune(n, key)
        
        ## SORTED option to enhance SO trees [WIP]
        # if self._sorted and not (self._hashed or self._slotted):
        #     self.__nodes.crop(n)
        # else:
        #     self.__nodes.prune(n, key)
            # if not self._mo:
            #     # NB: maybe delegate the _sorted to the container?
            #     self._sorted = True
    
    def prune_slots(self, n, key=FITNESS):
        """Prune each active slot independently.

        Args:
            n: Maximum nodes per slot.
            key: Node field used for comparison.

        Raises:
            ValueError: If the tree is not slotted.
        """
        if self._slotted:
            if self._channeled:
                # prune each channel separately inside each slot
                self.__nodes.prune_values(n, key, depth=1)
            else:
                # prune each slot separately
                self.__nodes.prune_values(n, key)
        else:
            raise ValueError('Trying to prune slots of an unslotted tree.')
        
    def archive_nodes(self, nodes, batchsize=None):
        """Add nodes to the configured archive, if one exists.

        Args:
            nodes: Candidate nodes to archive.
            batchsize: Size of batches to archive at a time, or ``None`` for no batching.

        Returns:
            ``None``. The archive is mutated when enabled.
        """
        if self.archive is not None:
            if not batchsize:
                self.archive.add_nodes(nodes)
            else:
                for node_batch in batched(nodes, batchsize):
                    self.archive.add_nodes(node_batch)

    def archive_tree(self, clear=False, batchsize=None):
        """Archive active tree nodes, optionally clearing the archive first.

        Args:
            clear: Whether to clear existing archive contents first.

        Returns:
            ``None``. The archive is mutated when enabled.
        """
        if self.archive is not None:
            if clear:
                self.archive.nodes.clear()
            if not batchsize:
                self.archive_nodes(self.nodes)
            else:
                for node_batch in batched(self.nodes, batchsize):
                    self.archive_nodes(node_batch)   
        # if self._sorted and not self._hashed and self.archive.arch_key is None:
        #     self.archive_nodes(self.__nodes[:self.archive_size])
        # else:
        #     self.archive_nodes(self.nodes)
    
    # TODO: refactor polotting for coherence
    def plot_1d(self, key): #TODO: vline for reference
        """Plot a one-dimensional distribution for a node field.

        Args:
            key: Node field name or callable returning a scalar value.

        Returns:
            The Seaborn/Matplotlib axes object.
        """
        from seaborn import histplot
        from numpy import array
        nodes_x = array(list(self.__nodes.map(key)))
        ax = histplot(x=nodes_x, label=f'Tree ({len(nodes_x)})', color='green', kde=True)
        if self.archive is not None:
            arch_x = array(list(self.archive.nodes.map(key)))
            return histplot(x=arch_x, label=f'Archive ({len(arch_x)})', color='red', kde=True, ax=ax)
        else:
            return ax

    def plot_2d(self, key, ref=None):
        """Plot a two-dimensional distribution for a node field.

        Args:
            key: Node field name or callable returning a two-element value.
            ref: Optional two-dimensional reference array.

        Returns:
            The Seaborn joint-plot object.
        """
        import pandas as pd
        from seaborn import jointplot
        from numpy import array
        nodes_xy = array(list(self.__nodes.map(key)))
        len_tree = len(nodes_xy)
        if self.archive is not None:
            arch_xy = array(list(self.archive.nodes.map(key)))
            len_arch = len(arch_xy)
        else:
            len_arch = 0
        data = pd.DataFrame()
        if len_tree > 0:
            data = pd.concat((data, pd.DataFrame({'source': f'Tree ({len_tree})',
                                                  'f1': nodes_xy[:, 0],
                                                  'f2': nodes_xy[:, 1]})),
                             ignore_index=True)
        if len_arch > 0:
            data = pd.concat((data, pd.DataFrame({'source': f'Archive ({len_arch})',
                                                  'f1': arch_xy[:, 0],
                                                  'f2': arch_xy[:, 1]})),
                             ignore_index=True)
        palette = {f'Tree ({len_tree})': 'green',
                   f'Archive ({len_arch})': 'red'}
        if ref is not None:
            len_ref = len(ref)
            data = pd.concat((pd.DataFrame({'source': f'Ref ({len_ref})',
                                            'f1': ref[:, 0],
                                            'f2': ref[:, 1]}), data),
                             ignore_index=True)
            palette.update({f'Ref ({len_ref})': 'k'})
        ax = jointplot(data, x='f1', y='f2', palette=palette, hue='source')
        return ax
    
    def plot_fitness(self, ref=None, n_obj=1):
        """Plot the search objective values.

        Args:
            ref: Optional reference points for two-objective plots.
            n_obj: Number of objectives; only one and two are supported.

        Returns:
            The plotting object returned by the selected plot method.

        Raises:
            NotImplementedError: If ``n_obj`` is not one or two.
        """
        if n_obj==2: # TODO: extend to more objectives
            ax = self.plot_2d(lambda nd: nd.fitness, ref)
        elif n_obj==1:
            ax = self.plot_1d(lambda nd: nd.fitness)
            ax.set_xlabel('fitness')
            ax.set_ylabel('#nodes')
            ax.legend()
        else:
            raise NotImplementedError("Many-objective plots not yet in place.")
        return ax
    
    def plot_jay(self, ref=None, n_obj=1):
        """Plot the main problem objective values used for archiving.

        Args:
            ref: Optional reference points for two-objective plots.
            n_obj: Number of objectives; only one and two are supported.

        Returns:
            The plotting object returned by the selected plot method.

        Raises:
            NotImplementedError: If ``n_obj`` is not one or two.
        """
        if n_obj==2: # TODO: extend to more objectives
            ax = self.plot_2d(lambda nd: nd.jay, ref)
        elif n_obj==1:
            ax = self.plot_1d(lambda nd: nd.jay)
            ax.set_xlabel('jay')
            ax.set_ylabel('#nodes')
            ax.legend()
        else:
            raise NotImplementedError("Many-objective plots not yet in place.")
        return ax
    
    def show_fitness(self,*args, **kwargs):
        """Display the fitness plot.

        Args:
            *args: Positional arguments forwarded to :meth:`plot_fitness`.
            **kwargs: Keyword arguments forwarded to :meth:`plot_fitness`.
        """
        import matplotlib.pyplot as plt
        _ = self.plot_fitness(*args, **kwargs)
        plt.show()

    def show_jay(self,*args, **kwargs):
        """Display the jay plot.

        Args:
            *args: Positional arguments forwarded to :meth:`plot_jay`.
            **kwargs: Keyword arguments forwarded to :meth:`plot_jay`.
        """
        import matplotlib.pyplot as plt
        _ = self.plot_jay(*args, **kwargs)
        plt.show()
        
    def dump(self, *args, **kwargs):
        """Serialize active nodes.

        Args:
            *args: Positional arguments passed to each node's ``dump``.
            **kwargs: Keyword arguments passed to each node's ``dump``.

        Returns:
            A list of serialized node mappings.
        """
        return [n.dump(*args, **kwargs) for n in self.nodes]

    def dump_to_file(self,
                     filename: str = None,
                     dirname: str = '.',
                     dated: bool = True,
                     breaklines: bool = False,
                     *args, **kwargs):
        """Write active nodes as JSON.

        Args:
            filename: Base output filename without the ``.json`` suffix.
            dirname: Output directory.
            dated: Whether to append a timestamp.
            breaklines: Whether to format selected JSON delimiters on new
                lines.
            *args: Positional arguments passed to :meth:`dump`.
            **kwargs: Keyword arguments passed to :meth:`dump`.

        Returns:
            ``None``. The file is written as a side effect.
        """
        from datetime import datetime
        from json import dumps as json_dumps
        from os.path import join
        if dated:
            suffix = '_' + str(datetime.now()).replace(' ', '_')
        else:
            suffix = ''
        filename = filename or 'archive'
        fname = filename + suffix + '.json'
        with open(join(dirname, fname), 'w') as w:
            dump_str = json_dumps(self.dump(*args, **kwargs))
            if breaklines:
                dump_str = dump_str.replace('},', '},\n')
                dump_str = dump_str.replace(', "', ',\n  "')
            w.write(dump_str)

    def pretty(self, *args, **kwargs):
        """Return a readable serialization of active nodes.

        Args:
            *args: Positional arguments passed to each node's ``pretty``.
            **kwargs: Keyword arguments passed to each node's ``pretty``.

        Returns:
            A string containing the formatted nodes.
        """
        pretty_str = ",\n".join([n.pretty(*args, **kwargs) for n in self.nodes])
        return pretty_str
