"""Tests for EntityManager — generational ID allocation and recycling."""

from secs.core.entity import EntityManager


class TestEntityCreation:
    def test_create_returns_unique_ids(self):
        em = EntityManager()
        e1 = em.create()
        e2 = em.create()
        e3 = em.create()
        assert len({e1, e2, e3}) == 3

    def test_created_entities_are_alive(self):
        em = EntityManager()
        e = em.create()
        assert em.is_alive(e)

    def test_len_tracks_alive_count(self):
        em = EntityManager()
        assert len(em) == 0
        em.create()
        em.create()
        assert len(em) == 2


class TestEntityDestruction:
    def test_destroyed_entity_is_not_alive(self):
        em = EntityManager()
        e = em.create()
        em.destroy(e)
        assert not em.is_alive(e)

    def test_destroy_decrements_count(self):
        em = EntityManager()
        e1 = em.create()
        e2 = em.create()
        em.destroy(e1)
        assert len(em) == 1

    def test_destroy_is_idempotent(self):
        em = EntityManager()
        e = em.create()
        em.destroy(e)
        em.destroy(e)  # Second destroy is a no-op
        assert len(em) == 0

    def test_destroy_nonexistent_is_noop(self):
        em = EntityManager()
        em.destroy(999999)  # Doesn't crash
        assert len(em) == 0


class TestGenerationalRecycling:
    def test_recycled_slot_gets_new_id(self):
        em = EntityManager()
        e1 = em.create()
        em.destroy(e1)
        e2 = em.create()  # Reuses slot 0 but with generation 1
        assert e1 != e2  # Different IDs despite same slot

    def test_stale_reference_is_not_alive(self):
        em = EntityManager()
        e1 = em.create()
        em.destroy(e1)
        e2 = em.create()  # Recycles the slot
        assert not em.is_alive(e1)  # Stale reference
        assert em.is_alive(e2)  # New entity is alive

    def test_multiple_recycles(self):
        em = EntityManager()
        ids = set()
        for _ in range(5):
            e = em.create()
            ids.add(e)
            em.destroy(e)
        # All IDs should be unique despite reusing slot 0
        assert len(ids) == 5


class TestIteration:
    def test_iter_yields_alive_entities(self):
        em = EntityManager()
        e1 = em.create()
        e2 = em.create()
        e3 = em.create()
        em.destroy(e2)
        alive = list(em)
        assert e1 in alive
        assert e2 not in alive
        assert e3 in alive

    def test_contains(self):
        em = EntityManager()
        e = em.create()
        assert e in em
        em.destroy(e)
        assert e not in em
