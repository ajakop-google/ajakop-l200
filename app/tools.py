from .db import list_stories as db_list_stories, load_story as db_load_story, save_story as db_save_story
import logging
from pydantic import BaseModel, Field

def list_stories():
    """
    Retrieves a list of all stored stories.
    
    Returns:
        A list of dictionaries containing story 'id' and 'title', or an error message.
    """
    result = db_list_stories()
    if isinstance(result, dict) and "error" in result:
        return f"Error: {result['error']}"
    if not result:
        return "No stories found in the database."
    
    # Format for user/agent readability
    formatted_stories = "\n".join([f"ID: {s['id']} - Title: {s['title']}" for s in result])
    return f"Stored Stories:\n{formatted_stories}"

class LoadStoryArgs(BaseModel):
    story_id: int = Field(description="The integer ID of the story to load.")

def load_story(args: LoadStoryArgs):
    """
    Retrieves the plot and details of a specific story by its ID.
    
    Args:
        args: LoadStoryArgs containing the story_id
        
    Returns:
        A string representation of the story details or an error message.
    """
    try:
        story_id = int(args.story_id)
    except ValueError:
        return "Error: Invalid ID format. Please provide an integer."
        
    result = db_load_story(story_id)
    if "error" in result:
        return f"Error: {result['error']}"
    
    return (
        f"Title: {result['title']}\n"
        f"Length: {result['length_desc']}\n"
        f"Sequel of ID: {result['sequel_of_id']}\n"
        f"Plot:\n{result['plot']}"
    )

class SaveStoryArgs(BaseModel):
    title: str = Field(description="The title of the story.")
    plot: str = Field(description="The markdown plot of the story.")
    length_desc: str = Field(description="Description of the story length.")
    sequel_of_id: int = Field(None, description="Optional integer ID of the parent story if this is a sequel.")

def save_story(args: SaveStoryArgs):
    """
    Saves a new story or sequel to the database.
    
    Args:
        args: SaveStoryArgs containing title, plot, length_desc, and optional sequel_of_id.
        
    Returns:
        A confirmation message or an error message.
    """
    sequel_of_id = args.sequel_of_id
    if sequel_of_id is not None:
        try:
            sequel_of_id = int(sequel_of_id)
        except ValueError:
            return "Error: Invalid Sequel ID format. Please provide an integer."

    result = db_save_story(args.title, args.plot, args.length_desc, sequel_of_id)
    if "error" in result:
        return f"Error: {result['error']}"
        
    return f"Success: Story '{args.title}' saved successfully with ID {result['id']}."

# Note: exit_loop requires ToolContext, which we will handle in agent definition
# or we can define it here if we import ToolContext.
# Let's try to define it here if possible, but it might be better to define it
# where the agent is defined to ensure correct imports from google.adk.

