#!/usr/bin/env python3
import os
import sys
import unittest

if __name__ == "__main__":
    loader = unittest.TestLoader()

    test_dir = sys.argv[1] if len(sys.argv) > 1 else "tests"

    # Discover from the repository root, so test packages load as
    # tests.docker.* and never shadow an installed package (docker).
    root = os.path.dirname(os.path.abspath(__file__))
    suite = loader.discover(test_dir, top_level_dir=root)
    runner = unittest.TextTestRunner()
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)