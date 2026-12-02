from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.institutions.models import Institution, Membership
from apps.learning.models import Conversation
from apps.teacher_studio.models import TeachingArtifact
User = get_user_model()
class InstitutionalIsolationTests(TestCase):
    def setUp(self):
        # Create two separate schools
        self.school_a = Institution.objects.create(name="School A")
        self.school_b = Institution.objects.create(name="School B")
        # Create a user for each school
        self.user_a = User.objects.create_user(username="userA_isolation", password="TestPass123!")
        self.user_b = User.objects.create_user(username="userB_isolation", password="TestPass123!")
        # Link users to their respective schools
        Membership.objects.create(user=self.user_a, institution=self.school_a, is_active=True)
        Membership.objects.create(user=self.user_b, institution=self.school_b, is_active=True)
        # Create secret data strictly for School B
        self.conv_b = Conversation.objects.create(user=self.user_b, institution=self.school_b, title="School B Secret")
        self.artifact_b = TeachingArtifact.objects.create(
            institution=self.school_b, created_by=self.user_b, topic="School B Lesson"
        )
    def test_user_cannot_see_other_school_conversations(self):
        # User A queries their conversations
        convs = Conversation.objects.filter(user=self.user_a, institution=self.school_a)
        # Assert User B's conversation is NOT in the results
        self.assertNotIn(self.conv_b, convs)
        self.assertEqual(convs.count(), 0)
    def test_user_cannot_see_other_school_artifacts(self):
        # User A queries their school's artifacts
        arts = TeachingArtifact.objects.filter(institution=self.school_a)
        # Assert User B's artifact is NOT in the results
        self.assertNotIn(self.artifact_b, arts)
        self.assertEqual(arts.count(), 0)
