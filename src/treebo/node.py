# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from collections import UserDict

FITNESS = "fitness"
JAY = "jay"
STERILE = "sterile"
ARCHIVABLE = "archivable"

class Node(UserDict):
    """Base mapping used to represent a search-tree node."""
    UUID = False
    
    def __init__(self, data=None, **kwargs):
        """Initialize a node from mapping data and keyword fields.

        Args:
            data: Initial mapping data.
            **kwargs: Additional node fields.
        """
        super().__init__(data, **kwargs)
        self.__id: int = None
    
    @property
    def id(self):
        """Return the node's unique identifier.

        Returns:
            The node's ID, or ``None`` if not set.
        """
        return self.__id if self.__id is not None else id(self)     # TODO: remove default and adapt tests?

    @id.setter
    def id(self, id):
        """Set the node's unique identifier.

        Args:
            id: The node's new ID.
        """
        self.__id = id

    @property
    def fitness(self):
        """Return the objective value used to evaluate this search node.

        Returns:
            The fitness value, which may be scalar or multi-objective, or
            ``None`` when unset.
        """
        return self.get(FITNESS, None)
    
    @fitness.setter
    def fitness(self, fitness):
        """Set the node fitness.

        Args:
            fitness: Scalar or vector objective value.
        """
        self[FITNESS] = fitness
    
    @property
    def jay(self):
        """Return the problem's main objective value used for archiving.

        The field defaults to ``fitness`` when no separate ``jay`` value has
        been assigned. Its ordering is determined by the configured
        comparison, not by this property itself.

        Returns:
            The ``jay`` value, or the node fitness when ``jay`` is unset.
        """
        return self.get(JAY, self.fitness)
    
    @jay.setter
    def jay(self, jay):
        """Set the secondary score.

        Args:
            jay: Secondary score used by the search problem.
        """
        self[JAY] = jay
    
    @property
    def sterile(self):
        """Return whether the node should not be expanded."""
        return self.get(STERILE, False)
    
    @sterile.setter
    def sterile(self, sterile: bool):
        """Set whether the node should not be expanded.

        Args:
            sterile: Whether this node should be excluded from expansion.
        """
        self[STERILE] = sterile
    
    @property   
    def archivable(self) -> bool:
        """Return the archive-admission flag.

        Returns:
            ``True`` or ``False`` when explicitly set, otherwise ``None``.
            Conditional archives interpret an unset value as false.
        """
        return self.get(ARCHIVABLE, None)
    
    @archivable.setter
    def archivable(self, archivable: bool) -> bool:
        """Set whether the node is eligible for archiving.

        Args:
            archivable: Whether this node may enter a conditional archive.
        """
        self[ARCHIVABLE] = archivable

    def compute(self):
        """Compute derived node data; subclasses should override this."""
        pass
    
    def dump(self):
        """Return the underlying mutable node mapping.

        Returns:
            The dictionary containing this node's fields.
        """
        retval = {}
        if self.id is not None:
            retval["id"] = self.id
        return retval | self.data

    def pretty(self):
        """Return a human-readable representation of the node fields.

        Returns:
            A formatted string representation.
        """
        pretty_str = "{\n"
        dumper = self.dump()
        for k, v in dumper.items():
            if k == "id" and isinstance(v, int):
                pretty_str += f"    \"{k}\": {v:_},\n"
            elif isinstance(k, str):
                pretty_str += f"    \"{k}\": {v},\n"
            else:
                pretty_str += f"    {k}: {v},\n"
        return pretty_str + "}"

    def branch(self, br: int = None):
        """Generate and instantiate child nodes.

        Args:
            br: Requested branching factor, or ``None`` for the subclass
                default.

        Returns:
            The instantiated child nodes.
        """
        return self._instantiate_children(self._give_birth(br))

    def branch_and_bound(self, tree, br: int = None):
        """Generate children using problem-specific branch-and-bound logic.

        Args:
            tree: Tree being searched.
            br: Requested branching factor.

        Raises:
            NotImplementedError: If the subclass does not implement the
                branch-and-bound operation.
        """
        raise NotImplementedError

    def _instantiate_children(self, candidates):
        raise NotImplementedError
    
    def _give_birth(self, br):
        raise NotImplementedError

