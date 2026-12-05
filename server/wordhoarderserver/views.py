import collections

from .models import Player, PlayerScore, DayData, BattleInstance
from .serializers import PlayerSerializer, PlayerScoreSerializer, DayDataSerializer, BattleSerializer
from rest_framework import viewsets
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.decorators import action, api_view, permission_classes, authentication_classes
from django.shortcuts import get_object_or_404
from django.contrib.auth.hashers import make_password
from rest_framework_simplejwt.tokens import AccessToken
from datetime import datetime, timedelta
from uuid import uuid4
from email_validator import EmailNotValidError, validate_email
import json
from .markov_v1 import phrase_generator

# Opens the words_dictionary.json file and loads it into a dictionary called words.
with open('wordhoarderserver/words_dictionary.json', 'r') as f:
    dictionary = json.load(f)

def creativeScore(word:str):
    cScore = 0

    for char in word.lower():
        if char in ['a', 'e', 'i', 'l', 'n', 'o', 'r', 's', 't', 'u']:
            cScore += 1
        elif char in ['d', 'g']:
            cScore += 2
        elif char in ['b', 'c', 'm', 'p']:
            cScore += 3
        elif char in ['f', 'h', 'v', 'w', 'y']:
            cScore += 4
        elif char in ['k']:
            cScore += 5
        elif char in ['j', 'x']:
            cScore += 8
        elif char in ['q', 'z']:
            cScore += 10

    return cScore

def score(word:str):
    # this rewards the user for using longer words
    score = len(word)-2

    # this rewards the user for using less common letters
    score += creativeScore(word)

    return score

def checkWord(word:str, phrase:str):
    # check that the word if at least 3 letters long
    if (len(word) < 3):
        return Response("Word has to be at least 3 characters long.", 418)

    # check that the word exists
    if word.lower() not in dictionary:
        return Response("Word is not in the english dictionary.", 418)

    # check that the word fits with the phrase
    character_counts = collections.Counter([char for char in phrase if char != ' '])
    input_chars = [char for char in word if char != ' ']

    for char in word:
        if char not in character_counts:
            return Response("A character not in the phrase was entered.", status=418)
        elif input_chars.count(char) > character_counts[char]:
            return Response("A character was used more times that it appears in the phrase.", status=418)

    return True

class PlayerViewSet(viewsets.ViewSet):
    queryset = Player.objects.all()
    # authentication_classes=[]
    serializer_class = PlayerSerializer

    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        """

        if self.action == "create":
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def list(self, request:Request):
        self.perform_authentication(request)

        admin = False
        user = None

        for a in request.authenticators:
            if isinstance(a, IsAdminUser):
                admin = True

            elif isinstance(a, JWTAuthentication):
                user = a.get_user(request.auth)

                self.checkNewDay(Player.objects.get(id=user.id))

        queryset = None

        if admin:
            queryset = Player.objects.all()
        elif user != None:
            queryset = Player.objects.filter(id=user.id)
    
        serializer = PlayerSerializer(queryset, many=True)
        return Response(serializer.data)

    def create(self, request:Request):
        body = request.data

        # make sure another user does not have the same name
        name = body["username"]

        if Player.objects.filter(username=name).exists():
            return Response("Another user with that username already exists.", 400)

        email = body["email"]

        emailError = None

        # check email
        try:
            validate_email(email, check_deliverability=False) # for ease of tests, we keep delivarability off
        except EmailNotValidError as e:
            emailError = str(e)

        if emailError != None:
            return Response("Your email was not formatted correctly. Reason: " + emailError, 400)

        p = body["password"]

        # check password
        check = check_password(p)
    
        if check != True:
            return Response(check, 400)

        Player.objects.create(
            username=name,
            email=email,
            password=make_password(p),
        )

        return Response("User created sucessfully.")

    def retrieve(self, request:Request, pk=None):
        self.perform_authentication(request)

        player = get_user(request)

        if player.id != int(pk):
            return Response("Players are only allowed to get their own data.", 401)

        self.checkNewDay(Player.objects.get(id=user.id))

        queryset = Player.objects.all()
        user = get_object_or_404(queryset, pk=pk)
        serializer = PlayerSerializer(user)
        return Response(serializer.data)

    # def update(self, request:Request, pk=None):
    #     self.perform_authentication(request)

    # def partial_update(self, request:Request, pk=None):
    #     self.perform_authentication(request)

    def destroy(self, request:Request, pk=None):
        self.perform_authentication(request)

        # make sure the id of the player is the same as the one being deleted
        player = get_user(request)

        if player.id != int(pk):
            return Response("Players can only delete themselves.", 401)

        # get player, then delete them
        p = Player.objects.get(id=pk)
        p.delete()

        return Response("Player deleted successfully.")

    @action(detail=True, methods=["POST"], url_path="createResetLink", url_name="createResetLink")
    def create_reset_password_link(self, request:Request, pk=None):
        # do one of 2 authentications: the first is from normal authentication
        # the second one is just from the user's username

        # if they are not logged into their account, they are able to enter their username
        self.perform_authentication(request)

        # get player from authenticator
        user = get_user(request)

        if int(pk) != user.id:
            return Response("Player ID did not match.", 401)

        # get player object
        player = Player.objects.get(id=pk)

        return newResetLink(player)

    def checkNewDay(self, player:Player):
        # this function is a helper function that checks for if the last day the player played is different from the current day
        # if so, it creates a new player score instance for the players current information, and then resets the players current information
        # it also resets the streak if the time since the last day has been greater than 1 day

        date = datetime.now().date()

        if player.lastDatePlayed != date:
            # make a new playerscore instance
            newScore = PlayerScore()

            newScore.date = player.lastDatePlayed
            newScore.player = player
            newScore.wordCount = len(player.currentList)

            prevCreativeScore = 0
            prevLongestCScore = 0

            # find more creative and longest word
            for word in player.currentList:
                cScore = creativeScore(word)

                # get the longest word, but also favor better creative scores
                if len(newScore.longestWord) < len(word) or (len(newScore.longestWord) == len(word) and prevLongestCScore < cScore):
                    newScore.longestWord = word
                    prevLongestCScore = cScore

                if prevCreativeScore < cScore:
                    newScore.creativeWord = word
                    prevCreativeScore = cScore

            newScore.save()

            # reset players information
            player.lastDatePlayed = date
            player.currentList = []

            # check for it the streak has ended
            if (date - player.lastDatePlayed).days > 1:
                player.streak = 0

            player.save()

    @action(detail=True, methods=["POST"], url_path="addWord", url_name="addWord")
    def addWord(self, request:Request, pk=None):
        # add the word to the players current list, if it fits the current phrase of the day, and isnt currently in the players list

        # make sure the pk and the players auth are the same
        self.perform_authentication(request)
        
        # get player from authenticator
        user = get_user(request)

        if int(pk) != user.id:
            return Response("Player ID did not match.", 401)

        self.checkNewDay(Player.objects.get(id=user.id))

        # get word
        word = request.data["word"].lower()

        # check that the word if at least 3 letters long
        if (len(word) < 3):
            return Response("Word has to be at least 3 characters long.", 418)

        # check that the word exists
        if word.lower() not in dictionary:
            return Response("Word is not in the english dictionary.", 418)

        # check that the word fits with the current days phrase

        # get current day
        dayData = DayData.objects.get(date=datetime.now().date())
        phrase = dayData.phrase.lower()

        character_counts = collections.Counter([char for char in phrase if char != ' '])
        input_chars = [char for char in word if char != ' ']

        for char in word:
            if char not in character_counts:
                return Response("A character not in the phrase was entered.", status=418)
            elif input_chars.count(char) > character_counts[char]:
                return Response("A character was used more times that it appears in the phrase.", status=418)

        # get player object
        player = Player.objects.get(id=pk)

        if len(player.currentList) == 0:
            dayData.playerCount += 1
            dayData.save() # increase the player count for today if this the players first day

            player.streak += 1 # also increase the players streak

        if not word in player.currentList:
            player.currentList.append(word)

        player.save()

        # to make everything work nicely, we send the score after the word is checked
        return Response({"status":"Accepted", "score":score(word)})

    @action(detail=True, methods=["GET"], url_path="getScores", url_name="getScores")
    def getScores(self, request:Request, pk=None):
        # return an object of all of the words in the players list scored
        
        # make sure the pk and the players auth are the same
        self.perform_authentication(request)
        
        # get player from authenticator
        user = get_user(request)

        if int(pk) != user.id:
            return Response("Player ID did not match.", 401)

        # get player object
        player = Player.objects.get(id=pk)

        self.checkNewDay(player)

        # make the dict
        scoreDict = {}

        for word in player.currentList:
            scoreDict.update({word:score(word)})

        return Response(scoreDict)

class PlayerScoreViewSet(viewsets.ViewSet):
    queryset = PlayerScore.objects.all()
    serializer_class = PlayerScoreSerializer

    def list(self, request:Request):
        # when listing, make sure to filter by the player id
        # get player id from auth token
        player = Player.objects.get(id=AccessToken.get(request.auth)["user_id"])

        queryset = PlayerScore.objects.filter(player=player)
        serializer = PlayerScoreSerializer(queryset, many=True)
        return Response(serializer.data)

    def retrieve(self, request:Request, pk=None):
        player = Player.objects.get(id=AccessToken.get(request.auth)["user_id"])

        queryset = PlayerScore.objects.filter(player=player)
        user = get_object_or_404(queryset, pk=pk)
        serializer = PlayerScoreSerializer(user)
        return Response(serializer.data)

class DayDataViewSet(viewsets.ViewSet):
    queryset = DayData.objects.all()
    serializer_class = DayDataSerializer

    def get_permissions(self):
        print(self.action)
        if self.action == "getCurrentDay": # should allow anyone to get the current day
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def list(self, request:Request):
        queryset = DayData.objects.all()
        serializer = DayDataSerializer(queryset, many=True)
        return Response(serializer.data)

    def retrieve(self, request:Request, pk=None):
        queryset = DayData.objects.all()
        day = get_object_or_404(queryset, pk=pk)
        serializer = DayDataSerializer(day)
        return Response(serializer.data)

    @action(detail=False, methods=["GET"], url_path="currentDay", url_name="currentDay")
    def getCurrentDay(self, request:Request):
        date = datetime.now().date()
        dayCount = DayData.objects.filter(date=date).count()
        
        # if the day does not exist, we should create one
        if dayCount == 0:
            newDay = DayData()

            phrase = phrase_generator()

            newDay.phrase = " ".join(phrase)
            newDay.date = date

            newDay.save()

        queryset = DayData.objects.all()
        day = get_object_or_404(queryset, date=date)
        serializer = DayDataSerializer(day)
        return Response(serializer.data)

        return Response(serializer.data)

class BattleViewSet(viewsets.ViewSet):
    queryset = BattleInstance.objects.all()
    serializer_class = BattleSerializer

    def list(self, request:Request):
        queryset = BattleInstance.objects.all()
        serializer = BattleSerializer(queryset, many=True)
        return Response(serializer.data)

    def retrieve(self, request:Request, pk=None):
        queryset = BattleInstance.objects.all()
        user = get_object_or_404(queryset, pk=pk)
        serializer = BattleSerializer(user)
        return Response(serializer.data)

    @action(detail=False, methods=["POST"], url_path="new", url_name="new")
    def make(self, request:Request):
        # get player
        player = Player.objects.get(user = get_user(request))

        # create a new BattleInstance
        newBI = BattleInstance()

        newBI.host = player.id
        newBI.playerUUIDs.append(player.id)
        newBI.teams = {"blue":[player.id], "red":[]}

        newBI.save()

        return Response("New Battle Instance Created")

    # function for a player to join a game
    @action(detail=True, methods=["POST"], url_path="join", url_name="join")
    def join(self, request:Request, pk=None):
        # get player
        player = Player.objects.get(user = get_user(request))

        bI = BattleInstance.objects.get(id=pk)

        if bI.startTime != datetime.min:
            return Response("Battle has already started, you cannot join at this time.", 418)

        if  player.id in bI.playerUUIDs:
            return Response("Player already joined this battle.", 418)
        
        bI.playerUUIDs.append(player.id)
        bI.playerWords[player.id] = []

        bI.save()

        return Response("Player joined battle successfully.")
    
    # function for a player to leave a game
    @action(detail=True, methods=["POST"], url_path="leave", url_name="leave")
    def leave(self, request:Request, pk=None):
        # get player
        player = Player.objects.get(user = get_user(request))

        bI = BattleInstance.objects.get(id=pk)

        if not player.id in bI.playerUUIDs:
            return Response("Player already joined this battle.", 418)
        
        bI.playerUUIDs.remove(player.id)

        bI.save()

        return Response("Player left battle successfully.")

    # function for players to switch teams
    @action(detail=True, methods=["POST"], url_path="setTeam", url_name="setTeam")
    def setTeam(self, request:Request, pk=None):
        # get player
        player = Player.objects.get(user = get_user(request))

        bI = BattleInstance.objects.get(id=pk)

        if bI.startTime != datetime.min:
            return Response("Battle has already started, you cannot change your team now.", 418)

        if not player.id in bI.playerUUIDs:
            return Response("Player is not in the battle.", 400)

        # get the team the player wants to go through through the data
        team = request.data["team"]

        bITeam = bI.teams[team]

        if bITeam == None:
            bI.teams[team] = [player.id]
        else:
            bI.teams[team].append(player.id)

        bI.save()

        return Response("Player changed to " + team + " successfully.")

    # function for players to add a word to their teams list
    @action(detail=True, methods=["POST"], url_path="addWord", url_name="addWord")
    def addWord(self, request:Request, pk=None):
        # get player
        player = Player.objects.get(user = get_user(request))

        bI = BattleInstance.objects.get(id=pk)

        if bI.startTime + bI.battleDuration < datetime.now():
            return Response("Battle has ended.", 418)

        if not player.id in bI.playerUUIDs:
            return Response("Player not in this battle.", 400)

        word = request.data["word"]

        # check word
        wordCheck = checkWord(word, bI.phrase)

        if wordCheck != True:
            return wordCheck

        bI.playerWords[player.id].append(word)

        return Response({"score":score(word)})

    # function to start game
    @action(detail=True, methods=["POST"], url_path="start", url_name="start")
    def start(self, request:Request, pk=None):
        # get time
        time = datetime.now()

        bI = BattleInstance.objects.get(id=pk)

        if bI.startTime == datetime.min:
            return Response("Battle has not started yet.", 418)

        if bI.startTime > time:
            return Response("Battle has already started.", 418)
        
        # get player
        player = Player.objects.get(user = get_user(request))

        if not player.id in bI.playerUUIDs and player.id != bI.host:
            return Response("Player is not the host.", 400)

        bI.startTime = time

        bI.save()

        return Response("Battle started successfully.")

    # function to get battle scores
    @action(detail=True, methods=["GET"], url_path="score", url_name="score")
    def score(self, request:Request, pk=None):
        # the player that calls for the battle scores really doesnt matter
        bI = BattleInstance.objects.get(id=pk)

        # make both a team score and a player score
        teamScore = {}
        playerScore = {}

        for id in bI.playerWords:
            pScore = 0

            for word in bI.playerWords[id]:
                pScore += score(word)

            # add the score to the player score and team score
            playerScore[id] = pScore

            # find the players team
            pTeam = None

            for team in bI.teams:
                if id in team:
                    pTeam = team
                    break

            if pTeam != None:
                teamScore[team] += pScore

        return Response({"playerScores":playerScore, "teamScores":teamScore})

@api_view(["POST"])
@permission_classes([])
@authentication_classes([])
def reset_password(request:Request, id):
    # get request body
    p = request.data["newPass"]

    # the request should send the id that the request was made from
    player = Player.objects.get(resetPasswordToken=id)

    # also make sure that the link hasn't expired
    if datetime.now().astimezone() > player.resetPasswordExpire or player.resetPasswordUsed == True:
        return Response("Reset Password Link has expired.")

    # check password
    check = check_password(p)

    if check != True:
        return Response(check)

    # update password
    player.set_password(p)
    player.resetPasswordUsed = True
    player.save()
    
    return Response("Password has been reset sucessfully.")

# function for if the player forget their password and can't log in, just uses the players username in order to send the email to the account associated with it
@api_view(["POST"])
@permission_classes([])
@authentication_classes([])
def create_reset_link(request:Request, username):
    # get player object
    player = Player.objects.get(username=username)

    if player == None:
        return Response("No account was associated with the given username.")

    return newResetLink(player)

# helper function to set the players new reset password link and send them an email
def newResetLink(player:Player):
    player.resetPasswordToken = uuid4().hex

    # set the link to expire in an hour
    player.resetPasswordExpire = datetime.now().astimezone() + timedelta(hours=1)
    player.resetPasswordUsed = False
    player.save()

    # send link to the users email
    passlink = "http://localhost:8000/reset_password/" + player.resetPasswordToken + "/"

    player.email_user("WordHoarder Reset Password Link", "The reset password link for the WordHoarder account of: " + player.username + " is:\n\n" + passlink + "\n\nDo not share this link with anyone else.")

    return Response("Reset Password Link sent.")

# password checking helper function
def check_password(password:str):
    if len(password) < 8:
        return "Password needs to be at least 8 characters."
    if not any(char.isnumeric() for char in password) or password.isalnum():
        return "Password needs at least 1 number and at least 1 symbol."

    return True

# helper function that makes it easy to get a user from the authenticator
def get_user(request:Request):
    for a in request.authenticators:
        if isinstance(a, JWTAuthentication):
            return a.get_user(request.auth)