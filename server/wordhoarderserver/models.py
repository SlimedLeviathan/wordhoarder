from django.db import models
from django.contrib.auth.models import AbstractUser, Group
from datetime import datetime

# our database classes get defined here
class Player(AbstractUser):
    custom_groups = models.ManyToManyField(
        Group,
        related_name='custom_users',
        blank=True,
    )

    # user django model has username, email and password already
    admin:bool = models.BooleanField(default=False)
    resetPasswordToken:str = models.CharField()
    resetPasswordExpire:datetime = models.DateTimeField(default=datetime.min)
    resetPasswordUsed:bool = models.BooleanField(default=True)
    currentList:list[str] = models.JSONField(default=list)
    lastDatePlayed:datetime = models.DateField()
    streak:int = models.IntegerField(default=0)
    # tracking of score to player comes from the playerscore model keeping the player id

    class Meta:
        verbose_name="Player"
        verbose_name_plural="Players"

class PlayerScore(models.Model):
    date:datetime = models.DateField()
    wordCount:int = models.IntegerField()
    longestWord:str = models.CharField()
    creativeWord:str = models.CharField()
    player = models.ManyToOneRel(Player.pk, Player, "player")

class DayData(models.Model):
    date:datetime = models.DateField()
    phrase:str = models.CharField()
    extraRules:str = models.JSONField(default={})
    longestWord:str = models.CharField(default="")
    creativeWord:str = models.CharField(default="")
    wordCountData:dict[int,int] = models.JSONField(default={})
    longestScoreData:dict[int,int] = models.JSONField(default={})
    creativeScoreData:dict[int,int] = models.JSONField(default={})
    playerCount:int = models.IntegerField(default=0)

    class Meta:
        verbose_name="Day Data"
        verbose_name_plural="Day Data"

class BattleInstance(models.Model):
    phrase:str = models.CharField()
    extraRules:str = models.JSONField(default={})
    startTime:datetime = models.DateTimeField(default=datetime.min)
    battleDuration:datetime = models.DateTimeField(default=datetime.min)
    playerUUIDs:list[str] = models.JSONField(default=[])
    playerWords:dict[str,list[str]] = models.JSONField(default={})
    teams:dict[str,list[str]] = models.JSONField(default={})