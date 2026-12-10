"""Run work in a background thread without leaking a database connection.

Every thread gets its own database connection, which Django only closes for
the request thread. A plain threading.Thread that touches the database leaves
its connection open until Python happens to clean the thread up — under load
that fills the database's connection slots ("remaining connection slots are
reserved…"). Use run_in_background() instead.
"""
import logging
import threading

from django.db import connections

logger = logging.getLogger(__name__)


def run_in_background(fn, *args, **kwargs):
    def run():
        try:
            fn(*args, **kwargs)
        except Exception:
            logger.exception('Background task %s failed', getattr(fn, '__name__', fn))
        finally:
            connections.close_all()      # this thread's connections only
    t = threading.Thread(target=run, daemon=True)
    t.start()
    return t
