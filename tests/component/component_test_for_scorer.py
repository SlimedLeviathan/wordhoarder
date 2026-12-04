# CREATED: NOVEMBER 18 2026 BY CHARLES KAUFMAN
# LAST EDITED: NOVEMBER 20 2026

import collections
import json

# Opens the words_dictionary.json file and loads it into a dictionary called words.
with open('data/words_dictionary.json', 'r') as f:
    dictionary = json.load(f)

with open('data/common.json', 'r') as f:
    common_words = json.load(f)

valid_words = []

verbose = False

# helper print to stop verboseness
def Print(text:str):
    global verbose

    if verbose:
        print(text)

# modified function that scores a word.
def component_test_word_scorer(word):
    # this rewards the user for using longer words
    score = len(word)-2

    # this rewards the user for using less common letters
    for char in word.lower():
        if char in ['a', 'e', 'i', 'l', 'n', 'o', 'r', 's', 't', 'u']:
            score += 1
        elif char in ['d', 'g']:
            score += 2
        elif char in ['b', 'c', 'm', 'p']:
            score += 3
        elif char in ['f', 'h', 'v', 'w', 'y']:
            score += 4
        elif char in ['k']:
            score += 5
        elif char in ['j', 'x']:
            score += 8
        elif char in ['q', 'z']:
            score += 10

    # bonus for using rarer words
    if word.lower() not in common_words:
        score *= 2

    return score

# modified function that checks if a user input is valid based on our contraints.
#   This includes:
#     1) Checking if a word is at minimum three letters long.
#     2) Checking if a word is valid. By checking if it is in the words_dictionary.json file,
#        we automatically exluded symbols, numbers, and punctuation.
#     3) Checking if a word is made up of letters from the phrase. This also includes making sure
#        that a letter was not used more than it appears in the phrase.
def component_test_check_input(output_characters, user_input):
    global valid_words

    word_valid = True
    min_input_length = 3
    character_counts = collections.Counter(output_characters)

    # Takes input from user.
    input_characters = [char for char in user_input if char != ' ']

    # Checks to see if the input is at least 3 characters long.
    if len(input_characters) < min_input_length:
        Print(f"ERROR: {user_input} is too short. Please enter a word that is at least 3 characters long.\n")
        return

    # Checks to see if input is valid word.
    if user_input.lower() not in dictionary:
        Print(f"ERROR: {user_input} is not a word in the dictionary.\n")
        word_valid = False
        return

    # Compares the characters in the user input to the characters in the output. If a character in the user input is 
    #   not in the output, it prints that the word is invalid. If a character in the user input was used more times 
    #   than it was in the output, it prints that the word is invalid. Else it is valid.
    if word_valid:
        for char in input_characters:
            if char not in character_counts:
                Print(f"ERROR: {user_input} has a character that is not in the phrase.\n")
                return
            elif input_characters.count(char) > character_counts[char]:
                Print(f"ERROR: {user_input} has a character that is used more times than in the phrase.\n")
                return
        valid_words.append(user_input)

    return True # return to tell the tester that the word was accepted

def scoreTest(v=False):
    print("Running Score Tests...")

    global valid_words, verbose

    verbose = v

    valid_words = []

    phrase_output = "I can't with the man in the yellow hat."
    out = [char for char in phrase_output if char != ' ']
    inputs = ['I', 'can', "can't", '       ', '', 'zealous', 'asdfgdsa', '998765', '[]()', 
            'yh+', "hat.", 'apple', 'yellow', 'man', 'the', '', 'in', 'with', 'hat', 'into', 
            'cat', 'dog', 'chat', 'within', 'hate', 'yell']

    expected_scores = {
        "can":12,
        "yellow":32,
        "man":12,
        "the":14,
        "with":24,
        "hat":14,
        "into":12,
        "cat":12,
        "chat":22,
        "within":32,
        "hate":18,
        "yell":18,
    }

    testsPassed = 0
    totalTests = 0
    
    for inp in inputs:
        value = component_test_check_input(out, inp)
        
        if value == None:
            totalTests += 1

            if not inp in expected_scores:
                testsPassed += 1

            else:
                Print(inp)


    Print("----------------------------------")


    for word in valid_words:
        score = component_test_word_scorer(word)
        Print(f"Valid Word: '{word}' | Score: {score}")

        totalTests += 1

        if expected_scores[word] == score:
            testsPassed += 1

    print("Score Tests Complete")

    return [testsPassed, totalTests]

# if this file is ran instead of as a group, auto do verbose
if __name__ == "__main__":
    tests = scoreTest(v=True)

    print(str(tests[0]) + " of " + str(tests[1]) + " tests passed.")