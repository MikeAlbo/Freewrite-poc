from litellm import completion
from typing import List, Dict

# get OpenAI key from environment
#todo: import key

#prompt for LLM
#todo: create LLM prompt


# generate response function
def generate_response(messages: List[Dict]) -> str:
  """ Call the LLM to get a response """
  response = completion(
      model = "openai/gpt-4",
      messages = messages,
      max_tokens = 1000
  )

  return response.choices[0].message.content



# parse LLM response
#todo: parse response

