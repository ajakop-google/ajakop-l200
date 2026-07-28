import unittest
import os
import sqlite3
from app.db import init_db, save_story, load_story, list_stories

class TestDB(unittest.TestCase):
    def setUp(self):
        # Use a separate test database with absolute path or ensure it's isolated
        self.db_path = os.path.abspath("test_stories.db")
        os.environ["DB_PATH"] = self.db_path
        # Remove if exists from previous crashed run
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        init_db()


    def tearDown(self):
        # Clean up test database
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        if "DB_PATH" in os.environ:
            del os.environ["DB_PATH"]


    def test_save_and_load_story(self):
        result = save_story("Test Title", "Test Plot", "Test Length")
        self.assertTrue(result.get("success"))
        
        story = load_story(result["id"])
        self.assertEqual(story["title"], "Test Title")
        self.assertEqual(story["plot"], "Test Plot")

    def test_sequel(self):
        # Save parent
        parent = save_story("Parent", "Plot 1", "Length 1")
        
        # Save sequel
        sequel = save_story("Sequel", "Plot 2", "Length 2", sequel_of_id=parent["id"])
        self.assertTrue(sequel.get("success"))
        
        loaded_sequel = load_story(sequel["id"])
        self.assertEqual(loaded_sequel["sequel_of_id"], parent["id"])

    def test_list_stories(self):
        save_story("Title 1", "Plot 1", "Length 1")
        save_story("Title 2", "Plot 2", "Length 2")
        
        stories = list_stories()
        self.assertEqual(len(stories), 2)

if __name__ == '__main__':
    unittest.main()
