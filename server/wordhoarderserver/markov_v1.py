# CREATED: OCTOBER 9 2026 BY CHARLES KAUFMAN
# LAST EDITED: NOVEMBER 20 2026
# ADAPTED FROM: https://benhoyt.com/writings/markov-chain/

# import json
import collections, random, os

# 1) w1 and w2 used to collect the next words for the Markov Chain. The underscores show 
#      which words are first in the chain.
# 2) possibilities is a dictionary that maps pairs of words to lists of possible next words.
# 3) file_name is the text file that the Markov Chain takes from.
# 4) number_of_words is the number of words to generate in the output.
# 5) catalyst is a word that is used to start the Markov Chain. If catalyst = '' then the 
#      catalyst is chosen randomly. NOTE: The catalyst must be a tuple of two words, e.g. 
#      catalyst = 'We', 'left'.

output_characters = []
character_counts = {}
dictionary = {}

def phrase_generator(catalyst = ""):
    w1 = w2 = '_'
    possibilities = collections.defaultdict(list)
    file_name = 'dracula.txt'
    number_of_words = 15

    # Checks to see if the file exists. If it does not, the program exits.
    if not os.path.isfile(file_name):
        print(f'Phrase Generator Error: File {file_name} not found.\n')
        return ""

    # Builds the possibilities dictionary from file_name.
    with open(file_name, 'r') as f:
        for line in f:
            for word in line.split():
                possibilities[w1, w2].append(word)
                w1, w2 = w2, word

    # Avoid empty possibles lists at end of input.
    possibilities[w1, w2].append('_')
    possibilities[w2, '_'].append('_')

    # Checks to see if the words in the catalyst is a key for the possibilities dictionary. 
    #   If not, catalyst = ''
    if catalyst != '' and catalyst not in possibilities:
        print(f'Phrase Generator Warning: Catalyst {catalyst} not found in {file_name}. Defaulting to empty string.\n')
        catalyst = ''


    # If catalyst = '', then the first two words are chosen randomly from the possibilities dictionary.
    if catalyst == '':
        w1, w2 = random.choice([k for k in possibilities if k[0][:1].isupper()])
    else:
        w1 = catalyst[0]
        w2 = catalyst[1]
    output = [w1, w2]


    # This generated the sentance. The sentance is added on to until it ends with a period, exclamation point, 
    #   or question mark. If the number of words is greater than number_of_words, the Markov Chain starts over 
    #   and loops until the number of words in the output is at most number_of_words.
    while True:
        while not output[-1].endswith('.') and not output[-1].endswith('!') and not output[-1].endswith('?'):
            word = random.choice(possibilities[w1, w2])
            output.append(word)
            w1, w2 = w2, word

        if len(output) >= number_of_words:
            if catalyst == '':
                w1, w2 = random.choice([k for k in possibilities if k[0][:1].isupper()])
            else:
                w1 = catalyst[0]
                w2 = catalyst[1]
            output = [w1, w2]
        else:
            break


    # Turns the output list into a list of characters, excluding spaces. It then counts the number a character
    #   appears in the output list.
    output_characters = [char for word in output for char in word if char != ' ']

    return output_characters