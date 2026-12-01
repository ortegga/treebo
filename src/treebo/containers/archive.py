# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from itertools import chain
from typing import Iterable, Callable, Union
from treebo.containers.node_list import NodeList
from treebo.node import Node, ARCHIVABLE
from treebo.containers.base import NodeContainer, ProxyContainer


class Archive(ProxyContainer):
    PRUNE_ADD_PRUNE = False

    # TODO: test & review archive classes wrt sorted assumptions, BnB MO references and lower-level control
    def __init__(self,
                 nodes: NodeContainer,
                 arch_size: int = 0,
                 arch_key: str = None):
        """Create an archive around a node container.

        Args:
            nodes: Underlying container.
            arch_size: Maximum number of retained nodes.
            arch_key: Node field used for ranking.
        """
        super().__init__(nodes)
        self.arch_size = arch_size
        self.arch_key = arch_key
        if nodes:
            self.nodes.prune(arch_size, arch_key)

    @property
    def reference(self):
        """Return the reference node(s) according to the archive's comparison.
        This can be a single node or a list of nodes, depending on the comparison."""
        return self.comparison.reference(nodes=self.nodes, 
                                         node_key=self.arch_key)

    @property
    def best(self):
        """Return the best archived node according to the archive's comparison.
        When the reference is multiple, this returns the first one in the reference.
        """
        return next(iter(self.reference), None)

    def add_nodes(self, nodes: Iterable[Node]):
        """Add candidates and enforce the archive size.

        Args:
            nodes: Candidate nodes to consider.
        """
        if self.PRUNE_ADD_PRUNE:
            to_add = self.comparison.selected(nodes=nodes,
                                              n=self.arch_size,
                                              node_key=self.arch_key)
            super().add_nodes(to_add)
        else:
            super().add_nodes(nodes)

        self.nodes.prune(self.arch_size, self.arch_key)

    def dump(self, *args, **kwargs):
        """Serialize archived nodes with their ``dump`` methods.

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
        """Write a JSON archive dump and return the created filename.

        Args:
            filename: Base output filename without the ``.json`` suffix.
            dirname: Output directory.
            dated: Whether to append a timestamp to the filename.
            breaklines: Whether to format selected JSON delimiters on new
                lines.
            *args: Positional arguments passed to :meth:`dump`.
            **kwargs: Keyword arguments passed to :meth:`dump`.

        Returns:
            The created filename.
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
        return fname


class ConditionalArchive(Archive):
    """Archive that accepts only nodes satisfying a condition."""
    # TODO: should be a mixin
    def __init__(self,
                 nodes: NodeContainer,
                 arch_size: int = 0,
                 arch_key: str = None,
                 condition: Union[str, Callable[[Node], bool]] = ARCHIVABLE):
        """Create an archive that filters subsequently added candidates.

        Args:
            nodes: Underlying node container.
            arch_size: Maximum retained nodes.
            arch_key: Ranking field.
            condition: Node field name or predicate used for admission.

        Notes:
            Initial nodes are not filtered by ``condition`` during
            construction.
        """
        
        if isinstance(condition, str):
            self._cond = lambda _node: _node.get(condition, False)
        elif isinstance(condition, Callable):
            self._cond = condition
        else:
            raise ValueError("ConditionalArchive condition must be a string or callable.")
            
        # NB: no pruning of nodes according to condition at creation !
        super().__init__(nodes=nodes,
                         arch_size=arch_size,
                         arch_key=arch_key)
    
    def add_nodes(self, nodes):
        """Add only candidates satisfying the archive condition.

        Args:
            nodes: Candidate nodes to filter and archive.
        """
        true_nodes = [nd for nd in nodes if self._cond(nd)]
        if true_nodes:
            super().add_nodes(true_nodes)



class DisplacementArchive(Archive):
    """Archive whose insertion reports displaced nodes."""
    # TODO: mixin?
    def __init__(self,
                nodes: NodeList,
                arch_size: int = 0,
                arch_key: str = None):
        """Create a displacement-reporting archive.

        Args:
            nodes: Underlying node container.
            arch_size: Maximum number of retained nodes.
            arch_key: Node field used for ranking.
        """
        # TODO: class intended to work with NodeList & NodeSet only atm
        super().__init__(nodes, 
                         arch_size=arch_size, 
                         arch_key=arch_key)
        # NB: no displacement upon creation, not needed for node-by-node addition

    def add_nodes(self, nodes: Iterable[Node]):
        """Add nodes and return those excluded by the size limit.

        Args:
            nodes: Candidate nodes to add.

        Returns:
            Nodes displaced by the archive capacity.
        """
        self.nodes.add_nodes(nodes)
        if len(self.nodes) > self.arch_size:
            all_nodes = self.comparison.sorted(nodes=self.nodes,
                                               node_key=self.arch_key)
            self.nodes.clear()
            self.nodes.add_nodes(all_nodes[:self.arch_size])

            return all_nodes[self.arch_size:]
        return []

    def append(self, node: Node):
        """Add one node and return any displaced nodes.

        Args:
            node: Candidate node to add.

        Returns:
            A list of nodes displaced by the insertion.
        """
        return self.add_nodes([node])