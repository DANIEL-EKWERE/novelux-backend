# from rest_framework import generics, permissions, filters, status
# from rest_framework.decorators import api_view, permission_classes
# from rest_framework.response import Response
# from rest_framework.views import APIView
# from django_filters.rest_framework import DjangoFilterBackend
# from django.shortcuts import get_object_or_404
# from django.db.models import F
# from .models import BookRequest, PromoBanner, Story, Genre, Tag, Bookmark, ReadingProgress, Rating
# from .serializers import (
#     PromoBannerSerializer, PromoBannerSerializer, StoryListSerializer, StoryDetailSerializer, StoryCreateUpdateSerializer,
#     GenreSerializer, TagSerializer, RatingSerializer
# )
# from .filters import StoryFilter
from .search import RankedSearchFilter
# from apps.users.permissions import IsAuthorOrReadOnly
# from apps.users.models import UserPreferences
# from apps.users.serializers import UserPreferencesSerializer


# class StoryListCreateView(generics.ListCreateAPIView):
#     queryset         = Story.objects.select_related('author', 'genre').prefetch_related('tags')
#     filter_backends  = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
#     filterset_class  = StoryFilter
#     search_fields    = ['title', 'description', 'author__username', 'tags__name']
#     ordering_fields  = ['created_at', 'total_views', 'average_rating', 'total_chapters']
#     ordering         = ['-created_at']

#     def get_serializer_class(self):
#         if self.request.method == 'POST':
#             return StoryCreateUpdateSerializer
#         return StoryListSerializer

#     def get_permissions(self):
#         if self.request.method == 'POST':
#             return [permissions.IsAuthenticated()]
#         return [permissions.AllowAny()]

#     def get_queryset(self):
#         qs = super().get_queryset()
#         if self.request.method == 'GET':
#             if self.request.user.is_authenticated and story.author == self.request.user:
#                 return qs  # Authors can see all their stories, including drafts:
#             qs = qs.exclude(status=Story.STATUS_DRAFT)
#         return qs


# class StoryDetailView(generics.RetrieveUpdateDestroyAPIView):
#     queryset     = Story.objects.select_related('author', 'genre').prefetch_related('tags')
#     lookup_field = 'slug'

#     def get_serializer_class(self):
#         if self.request.method in ('PUT', 'PATCH'):
#             return StoryCreateUpdateSerializer
#         return StoryDetailSerializer

#     def get_permissions(self):
#         if self.request.method in ('PUT', 'PATCH', 'DELETE'):
#             return [IsAuthorOrReadOnly()]
#         return [permissions.AllowAny()]

#     def retrieve(self, request, *args, **kwargs):
#         instance = self.get_object()
#         # Increment view count
#         Story.objects.filter(pk=instance.pk).update(total_views=F('total_views') + 1)
#         serializer = self.get_serializer(instance)
#         return Response(serializer.data)


# # class MyStoriesView(generics.ListAPIView):
# #     serializer_class   = StoryListSerializer
# #     permission_classes = [permissions.IsAuthenticated]

# #     def get_queryset(self):
# #         return Story.objects.filter(author=self.request.user).select_related('genre').prefetch_related('tags')


# # class TrendingStoriesView(generics.ListAPIView):
# #     serializer_class = StoryListSerializer

# #     def get_queryset(self):
# #         return Story.objects.exclude(status=Story.STATUS_DRAFT).order_by('-total_views')[:20]


# # class FeaturedStoriesView(generics.ListAPIView):
# #     serializer_class = StoryListSerializer

# #     def get_queryset(self):
# #         return Story.objects.filter(is_featured=True).exclude(status=Story.STATUS_DRAFT)


# # class WorldFamousStoriesView(generics.ListAPIView):
# #     serializer_class = StoryListSerializer

# #     def get_queryset(self):
# #         if self.request.user.is_authenticated:
# #             gender = UserPreferences.objects.get(user=self.request.user).gender
# #         else:
# #             gender = None
# #         if gender is not None:
# #             return Story.objects.filter(is_world_famous=True, gender=gender).exclude(status=Story.STATUS_DRAFT)
# #         return Story.objects.filter(is_world_famous=True).exclude(status=Story.STATUS_DRAFT)


# # class CompletedStoriesView(generics.ListAPIView):
# #     serializer_class = StoryListSerializer

# #     def get_queryset(self):
# #         return Story.objects.filter(is_completed=True).exclude(status=Story.STATUS_DRAFT)
    
    
# # class AfricanFolktaleStoriesView(generics.ListAPIView):
# #     serializer_class = StoryListSerializer

# #     def get_queryset(self):
# #         return Story.objects.filter(is_african_folktale=True).exclude(status=Story.STATUS_DRAFT)




# # class FreeDownloadStoriesView(generics.ListAPIView):
# #     serializer_class = StoryListSerializer

# #     def get_queryset(self):
# #         return Story.objects.filter(is_free_download=True).exclude(status=Story.STATUS_DRAFT)


# # class EditorsPickView(generics.ListAPIView):
# #     serializer_class = StoryListSerializer

# #     def get_queryset(self):
# #         return Story.objects.filter(is_editors_pick=True).exclude(status=Story.STATUS_DRAFT)


# def published_stories(self.request.user):
#     """Base queryset: excludes drafts, eager-loads relations."""
#     return Story.objects.exclude(status=Story.STATUS_DRAFT)\
#                         .select_related('genre')\
#                         .prefetch_related('tags')


# def apply_gender_filter(qs, user):
#     """Filter queryset by user gender preference if available."""
#     if user.is_authenticated:
#         prefs = UserPreferences.objects.filter(user=user).first()
#         gender = prefs.gender if prefs else None
#         if gender is not None:
#             return qs.filter(gender=gender)
#     return qs

# from django.db.models import Count

# class MyStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer
#     permission_classes = [permissions.IsAuthenticated]

#     def get_queryset(self):
#         return Story.objects.filter(author=self.request.user)\
#                             .annotate(real_count=Count('chapters'))\
#                             .select_related('genre')\
#                             .prefetch_related('tags')\
#                             .order_by('-created_at')


# class TrendingStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         qs = published_stories(self.request.user).order_by('-total_views')
#         return qs[:20]


# class FeaturedStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         qs = published_stories(self.request.user).filter(is_featured=True)
#         return qs


# class WorldFamousStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         qs = published_stories(self.request.user).filter(is_world_famous=True)
#         return qs


# class CompletedStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         qs = published_stories(self.request.user).filter(is_completed=True)
#         return qs


# class AfricanFolktaleStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         qs = published_stories(self.request.user).filter(is_african_folktale=True)
#         return qs


# class FreeDownloadStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         qs = published_stories(self.request.user).filter(is_free_download=True)
#         return qs


# class EditorsPickView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         qs = published_stories(self.request.user).filter(is_editors_pick=True)
#         return qs
    
    

# class BookmarkView(APIView):
#     permission_classes = [permissions.IsAuthenticated]

#     def post(self, request, slug):
#         story = get_object_or_404(Story, slug=slug)
#         _, created = Bookmark.objects.get_or_create(user=request.user, story=story)
#         return Response({'bookmarked': True}, status=201 if created else 200)

#     def delete(self, request, slug):
#         story = get_object_or_404(Story, slug=slug)
#         Bookmark.objects.filter(user=request.user, story=story).delete()
#         return Response({'bookmarked': False}, status=204)


# class MyBookmarksView(generics.ListAPIView):
#     serializer_class   = StoryListSerializer
#     permission_classes = [permissions.IsAuthenticated]

#     def get_queryset(self):
#         return Story.objects.filter(bookmarked_by__user=self.request.user)


# class UpdateReadingProgressView(APIView):
#     permission_classes = [permissions.IsAuthenticated]

#     def post(self, request, slug):
#         story = get_object_or_404(Story, slug=slug)
#         progress, _ = ReadingProgress.objects.get_or_create(user=request.user, story=story)
#         progress.last_chapter   = request.data.get('last_chapter', progress.last_chapter)
#         progress.last_paragraph = request.data.get('last_paragraph', progress.last_paragraph)
#         progress.save()
#         return Response({'detail': 'Progress saved.'})


# class RateStoryView(generics.CreateAPIView):
#     serializer_class   = RatingSerializer
#     permission_classes = [permissions.IsAuthenticated]

#     def perform_create(self, serializer):
#         story = get_object_or_404(Story, slug=self.kwargs['slug'])
#         Rating.objects.filter(user=self.request.user, story=story).delete()
#         serializer.save(user=self.request.user, story=story)


# class GenreListView(generics.ListAPIView):
#     serializer_class = GenreSerializer
#     queryset         = Genre.objects.all()
#     pagination_class = None


# class TagListView(generics.ListAPIView):
#     serializer_class = TagSerializer
#     queryset         = Tag.objects.all()
#     pagination_class = None


# class PromoBannersView(APIView):
#     # \"\"\"GET /api/stories/banners/\"\"\"
#     permission_classes = [permissions.AllowAny]
 
#     def get(self, request):
#         banners = PromoBanner.objects.filter(is_active=True)
#         if not banners.exists():
#             # Fallback hardcoded
#             return Response([
#                 {'id': 1, 'title': 'New Arrivals This Week',
#                  'image': None, 'slug': '', 'color': '#C15F3C'},
#                 {'id': 2, 'title': 'Top Romance Picks',
#                  'image': None, 'slug': '', 'color': '#6B3FA0'},
#                 {'id': 3, 'title': 'African Bestsellers',
#                  'image': None, 'slug': '', 'color': '#1B5E20'},
#             ])
#         serializer = PromoBannerSerializer(banners, many=True,
#                                            context={'request': request})
#         return Response(serializer.data)

# # class PromoBannersView(APIView):
# #     # \"\"\"GET /api/stories/banners/ — promotional banners for home carousel\"\"\"
# #     permission_classes = [permissions.AllowAny]
 
# #     def get(self, request):
# #         # Hardcoded for now — replace with DB model when ready
# #         banners = [
# #             {
# #                 'id':    1,
# #                 'image': None,   # or absolute URL to banner image
# #                 'title': 'New Arrivals This Week',
# #                 'slug':  '',     # story slug to navigate to on tap
# #                 'color': '#C15F3C',
# #             },
# #             {
# #                 'id':    2,
# #                 'image': None,
# #                 'title': 'Top Romance Picks',
# #                 'slug':  '',
# #                 'color': '#6B3FA0',
# #             },
# #             {
# #                 'id':    3,
# #                 'image': None,
# #                 'title': 'African Bestsellers',
# #                 'slug':  '',
# #                 'color': '#1B5E20',
# #             },
# #         ]
# #         return Response(banners)


 
 
# class BookRequestView(APIView):
#     # \"\"\"POST /api/stories/request/\"\"\"
#     permission_classes = [permissions.AllowAny]
 
#     def post(self, request):
#         title  = request.data.get('title', '').strip()
#         author = request.data.get('author', '').strip()
#         if not title:
#             return Response({'detail': 'title required'},
#                             status=status.HTTP_400_BAD_REQUEST)
#         BookRequest.objects.create(
#             title=title,
#             author=author,
#             requested_by=request.user if request.user.is_authenticated else None,
#         )
#         return Response({'detail': 'Request received. Thank you!'})

# from rest_framework.decorators import api_view, permission_classes
# from rest_framework.permissions import IsAuthenticated

# @api_view(['POST'])
# @permission_classes([IsAuthenticated])
# def apply_for_contract(request, slug):
#     """
#     POST /api/stories/<slug>/apply-contract/
#     Author manually applies for a contract once their story hits threshold.
#     """
#     from django.shortcuts import get_object_or_404
#     from apps.chapters.models import Chapter

#     story = get_object_or_404(Story, slug=slug, author=request.user)

#     if not story.contract_eligible:
#         return Response(
#             {'detail': 'This story has not yet reached the chapter threshold.'},
#             status=400,
#         )
#     if story.contract_status != 'none':
#         return Response(
#             {'detail': 'A contract application already exists for this story.'},
#             status=400,
#         )

#     # Flip all pre-review chapters into the SE queue
#     pre_review = [Chapter.STATUS_DRAFT, Chapter.STATUS_SUBMITTED]
#     Chapter.objects.filter(story=story, status__in=pre_review).update(
#         status=Chapter.STATUS_PENDING_REVIEW
#     )

#     # Create ContractApplication and lock the story
#     from apps.editorial.models import ContractApplication, AuthorEditorLink

#     def _resolve_se(author):
#         try:
#             link = AuthorEditorLink.objects.select_related('assigned_se').get(author=author)
#             return link.assigned_se
#         except AuthorEditorLink.DoesNotExist:
#             return None

#     ContractApplication.objects.get_or_create(
#         story=story,
#         defaults={
#             'author': request.user,
#             'assigned_se': _resolve_se(request.user),
#             'status': ContractApplication.STATUS_PENDING,
#         }
#     )

#     Story.objects.filter(pk=story.pk).update(contract_status='under_review')

#     return Response({'status': 'applied', 'contract_status': 'under_review'})










from rest_framework import generics, permissions, filters, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404
from django.db.models import F
from .models import BookRequest, PromoBanner, Story, Genre, Tag, Bookmark, ReadingProgress, Rating, StoryCharacter, StoryLike
from .serializers import (
    PromoBannerSerializer, PromoBannerSerializer, StoryListSerializer, StoryDetailSerializer, StoryCreateUpdateSerializer,
    GenreSerializer, TagSerializer, RatingSerializer, StoryCharacterSerializer
)
from .filters import StoryFilter
from apps.users.permissions import IsAuthorOrReadOnly
from apps.users.models import UserPreferences
from apps.users.serializers import UserPreferencesSerializer


class StoryListCreateView(generics.ListCreateAPIView):
    queryset         = Story.objects.select_related('author', 'genre').prefetch_related('tags')
    # RankedSearchFilter runs last so its relevance order wins over the
    # default ordering (an explicit ?ordering= still takes precedence).
    filter_backends  = [DjangoFilterBackend, filters.OrderingFilter, RankedSearchFilter]
    filterset_class  = StoryFilter
    ordering_fields  = ['created_at', 'total_views', 'average_rating', 'total_chapters', 'total_comments', 'word_count', 'total_tips', 'total_likes', 'status']
    ordering         = ['-created_at']

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return StoryCreateUpdateSerializer
        return StoryListSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def get_queryset(self):
        from django.db.models import Q
        qs = super().get_queryset()
        if self.request.method == 'GET':
            # Hide drafts, except an author's own
            if self.request.user.is_authenticated:
                qs = qs.exclude(
                    Q(status=Story.STATUS_DRAFT) & ~Q(author=self.request.user)
                )
            else:
                qs = qs.exclude(status=Story.STATUS_DRAFT)
            qs = exclude_explicit(qs, self.request.user)
        return qs


class StoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset     = Story.objects.select_related('author', 'genre').prefetch_related('tags')
    lookup_field = 'slug'

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return StoryCreateUpdateSerializer
        return StoryDetailSerializer

    def get_permissions(self):
        if self.request.method in ('PUT', 'PATCH', 'DELETE'):
            return [IsAuthorOrReadOnly()]
        return [permissions.AllowAny()]

    def get_object(self):
        story = super().get_object()
        from .models import explicit_blocked
        if explicit_blocked(story, self.request.user):
            from django.http import Http404
            raise Http404
        return story

    def update(self, request, *args, **kwargs):
        story = self.get_object()
        new_cover = request.FILES.get('cover_image')

        # Cover changes on contracted stories need SE review — queue the file,
        # then apply the remaining non-cover fields (title, synopsis, etc.)
        # directly so the rest of the save isn't lost.
        if new_cover and story.contract_status == 'signed':
            cover_resp = self._create_cover_request(request, story, new_cover)
            if hasattr(request.data, '_mutable'):
                request.data._mutable = True
            request.data.pop('cover_image', None)
            response = super().update(request, *args, **kwargs)
            response.data['cover_review'] = cover_resp.data
            return response

        return super().update(request, *args, **kwargs)

    def _create_cover_request(self, request, story, cover_file):
        from .models import StoryCoverRequest

        # Only one pending cover request at a time per story
        if StoryCoverRequest.objects.filter(
            story=story, status=StoryCoverRequest.STATUS_PENDING
        ).exists():
            return Response(
                {'detail': 'You already have a pending cover change in review.'},
                status=400,
            )

        cover_req = StoryCoverRequest.objects.create(
            story         = story,
            author        = request.user,
            pending_cover = cover_file,
        )

        try:
            from apps.editorial.models import AuthorEditorLink
            from apps.notifications.services import create_notification
            link = AuthorEditorLink.objects.filter(
                author=request.user
            ).select_related('assigned_se').first()
            if link and link.assigned_se:
                create_notification(
                    link.assigned_se,
                    'cover_change_review',
                    f'{request.user.username} submitted a new cover for '
                    f'"{story.title}" — review required.',
                )
        except Exception:
            pass

        return Response({
            'ok':     True,
            'status': 'in_review',
            'detail': 'Your new cover has been submitted for SE review. It will go live once approved.',
            'cover_request_id': cover_req.pk,
        }, status=202)

    def retrieve(self, request, *args, **kwargs):
        from datetime import date
        from django.db.models import F
        from .models import StoryDailyStats, UserStoryInteraction

        instance = self.get_object()

        # Determine if this is a first-time view to prevent count inflation
        already_viewed = False
        if request.user.is_authenticated:
            interaction, created = UserStoryInteraction.objects.get_or_create(
                user=request.user, story=instance,
                defaults={'viewed': True},
            )
            if not created:
                already_viewed = interaction.viewed
                if not interaction.viewed:
                    interaction.viewed = True
                    interaction.save(update_fields=['viewed', 'last_seen'])
        else:
            # Best-effort deduplication for anonymous users via session
            viewed_key = 'viewed_stories'
            viewed_stories = request.session.get(viewed_key, [])
            if instance.pk in viewed_stories:
                already_viewed = True
            else:
                viewed_stories.append(instance.pk)
                request.session[viewed_key] = viewed_stories
                request.session.modified = True

        if not already_viewed:
            Story.objects.filter(pk=instance.pk).update(total_views=F('total_views') + 1)
            today = date.today()
            StoryDailyStats.objects.get_or_create(story=instance, date=today)
            StoryDailyStats.objects.filter(story=instance, date=today).update(
                views=F('views') + 1
            )

        serializer = self.get_serializer(instance)
        return Response(serializer.data)


# class MyStoriesView(generics.ListAPIView):
#     serializer_class   = StoryListSerializer
#     permission_classes = [permissions.IsAuthenticated]

#     def get_queryset(self):
#         return Story.objects.filter(author=self.request.user).select_related('genre').prefetch_related('tags')


# class TrendingStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         return Story.objects.exclude(status=Story.STATUS_DRAFT).order_by('-total_views')[:20]


# class FeaturedStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         return Story.objects.filter(is_featured=True).exclude(status=Story.STATUS_DRAFT)


# class WorldFamousStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         if self.request.user.is_authenticated:
#             gender = UserPreferences.objects.get(user=self.request.user).gender
#         else:
#             gender = None
#         if gender is not None:
#             return Story.objects.filter(is_world_famous=True, gender=gender).exclude(status=Story.STATUS_DRAFT)
#         return Story.objects.filter(is_world_famous=True).exclude(status=Story.STATUS_DRAFT)


# class CompletedStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         return Story.objects.filter(is_completed=True).exclude(status=Story.STATUS_DRAFT)
    
    
# class AfricanFolktaleStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         return Story.objects.filter(is_african_folktale=True).exclude(status=Story.STATUS_DRAFT)




# class FreeDownloadStoriesView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         return Story.objects.filter(is_free_download=True).exclude(status=Story.STATUS_DRAFT)


# class EditorsPickView(generics.ListAPIView):
#     serializer_class = StoryListSerializer

#     def get_queryset(self):
#         return Story.objects.filter(is_editors_pick=True).exclude(status=Story.STATUS_DRAFT)


def exclude_explicit(qs, user=None, request=None):
    """Hide stories that must not be public: those in deactivated genres, and
    explicit ones while the PlatformSettings show_explicit_content switch is
    OFF, and mature ones (explicit or 18+) when the viewer has the parental
    PIN lock on.

    Must stay in lockstep with models.explicit_blocked — this is the list-level
    half of the same gate, and a story slipping through here would appear in
    search and carousels even though its detail page 404s.
    Authors keep seeing their own stories when a user is given."""
    from .models import PlatformSettings, viewer_pin_locked
    from django.db.models import Q
    # Taken down by the chief editor, or written by a banned author
    hidden = Q(genre__is_active=False) | Q(status='rejected') | Q(author__is_banned=True)
    pin_locked = viewer_pin_locked(user)
    if not PlatformSettings.explicit_visible() or pin_locked:
        hidden = hidden | Q(is_explicit=True)
    if pin_locked:
        hidden = hidden | Q(age_rating='18+')
    if user is not None and getattr(user, 'is_authenticated', False):
        return qs.exclude(hidden & ~Q(author=user))
    return qs.exclude(hidden)


def published_stories(user=None):
    """Base queryset: excludes drafts and hidden explicit stories,
    eager-loads relations."""
    qs = Story.objects.exclude(status=Story.STATUS_DRAFT)\
                      .select_related('genre')\
                      .prefetch_related('tags')
    return exclude_explicit(qs, user)


def prefer_gender(qs, user):
    """Rank stories matching the user's gender preference first, without
    hiding the rest. Only used by the recommendation feed — every other
    listing shows all stories regardless of gender."""
    if user.is_authenticated:
        prefs = UserPreferences.objects.filter(user=user).first()
        gender = prefs.gender if prefs else None
        if gender:
            from django.db.models import Case, When, IntegerField
            return qs.annotate(
                _gender_rank=Case(When(gender=gender, then=0), default=1,
                                  output_field=IntegerField())
            ).order_by('_gender_rank', *qs.query.order_by)
    return qs

from django.db.models import Count

class MyStoriesView(generics.ListAPIView):
    serializer_class = StoryListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Story.objects.filter(author=self.request.user)\
                            .annotate(real_count=Count('chapters'))\
                            .select_related('genre')\
                            .prefetch_related('tags')\
                            .order_by('-created_at')


def _promoted_qs(category, user=None):
    """Return a Story queryset of active promoted stories for a category, or None."""
    from django.utils.timezone import now as tz_now
    try:
        from apps.editorial.models import StoryPromotion
        ids = list(
            StoryPromotion.objects.filter(
                category=category,
                status=StoryPromotion.STATUS_ACTIVE,
                starts_at__lte=tz_now(),
                expires_at__gt=tz_now(),
            ).values_list('story_id', flat=True)
        )
        if ids:
            return exclude_explicit(
                Story.objects.filter(pk__in=ids).select_related('genre').prefetch_related('tags'),
                user,
            )
    except Exception:
        pass
    return None


def with_shelf(key, organic, user=None, limit=200):
    """A shelf as the app shows it: the Promotion team's live placements
    first (slot order), then SE promotion slots, then the shelf's usual books
    (minus duplicates). Without any placement the usual queryset is returned
    untouched."""
    try:
        from apps.promotion.models import live_story_ids
        ids = live_story_ids(key)
    except Exception:
        ids = []
    legacy = _promoted_qs(key, user)
    if legacy is not None:
        ids += [pk for pk in legacy.values_list('pk', flat=True) if pk not in ids]
    if not ids:
        return organic
    by_id = {s.pk: s for s in exclude_explicit(
        Story.objects.exclude(status__in=['draft', 'rejected']).filter(pk__in=ids)
        .select_related('genre', 'author').prefetch_related('tags'), user)}
    promoted = [by_id[i] for i in ids if i in by_id]
    taken = {s.pk for s in promoted}
    rest = organic[:limit] if hasattr(organic, 'query') else organic
    return promoted + [s for s in rest if s.pk not in taken]


class TrendingStoriesView(generics.ListAPIView):
    serializer_class = StoryListSerializer

    def get_queryset(self):
        from .ranking import rotate
        # Trending = what's being read this week (momentum), lightly rotated
        qs = published_stories(self.request.user)
        return with_shelf('trending', rotate(qs, self.request, 'trending', 20, momentum=True, tail=0)[:20],
                          self.request.user)


class FeaturedStoriesView(generics.ListAPIView):
    serializer_class = StoryListSerializer

    def get_queryset(self):
        from .ranking import rotate
        qs = published_stories(self.request.user).filter(is_featured=True)
        return with_shelf('featured', rotate(qs, self.request, 'featured'), self.request.user)


class WorldFamousStoriesView(generics.ListAPIView):
    serializer_class = StoryListSerializer

    def get_queryset(self):
        from .ranking import rotate
        qs = published_stories(self.request.user).filter(is_world_famous=True)
        return rotate(qs, self.request, 'world-famous')


class CompletedStoriesView(generics.ListAPIView):
    serializer_class = StoryListSerializer

    def get_queryset(self):
        from .ranking import rotate
        # Ticked "completed" or marked completed by status — both are finished books
        qs = published_stories(self.request.user).filter(Q(is_completed=True) | Q(status='completed'))
        return rotate(qs, self.request, 'completed')


class AfricanFolktaleStoriesView(generics.ListAPIView):
    serializer_class = StoryListSerializer

    def get_queryset(self):
        from .ranking import rotate
        qs = published_stories(self.request.user).filter(is_african_folktale=True)
        return rotate(qs, self.request, 'african-folktale')


class FreeDownloadStoriesView(generics.ListAPIView):
    serializer_class = StoryListSerializer

    def get_queryset(self):
        from .ranking import rotate
        qs = published_stories(self.request.user).filter(is_free_download=True)
        return rotate(qs, self.request, 'free-download')


class EditorsPickView(generics.ListAPIView):
    serializer_class = StoryListSerializer

    def get_queryset(self):
        from .ranking import rotate
        qs = published_stories(self.request.user).filter(is_editors_pick=True)
        return with_shelf('editors-pick', rotate(qs, self.request, 'editors-pick'), self.request.user)
    
    

class BookmarkView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, slug):
        story = get_object_or_404(Story, slug=slug)
        _, created = Bookmark.objects.get_or_create(user=request.user, story=story)
        return Response({'bookmarked': True}, status=201 if created else 200)

    def delete(self, request, slug):
        story = get_object_or_404(Story, slug=slug)
        Bookmark.objects.filter(user=request.user, story=story).delete()
        return Response({'bookmarked': False}, status=204)


class StoryLikeView(APIView):
    """POST   /api/stories/<slug>/like/  — like a story
    DELETE /api/stories/<slug>/like/  — remove the like
    Both are idempotent; total_likes only changes when a like is actually
    created or removed."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, slug):
        story = get_object_or_404(Story, slug=slug)
        _, created = StoryLike.objects.get_or_create(user=request.user, story=story)
        if created:
            Story.objects.filter(pk=story.pk).update(total_likes=F('total_likes') + 1)
        story.refresh_from_db(fields=['total_likes'])
        return Response({'liked': True, 'total_likes': story.total_likes},
                        status=201 if created else 200)

    def delete(self, request, slug):
        story = get_object_or_404(Story, slug=slug)
        deleted, _ = StoryLike.objects.filter(user=request.user, story=story).delete()
        if deleted:
            Story.objects.filter(pk=story.pk, total_likes__gt=0).update(
                total_likes=F('total_likes') - 1)
        story.refresh_from_db(fields=['total_likes'])
        return Response({'liked': False, 'total_likes': story.total_likes})


class MyBookmarksView(generics.ListAPIView):
    serializer_class   = StoryListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Books that became hidden (explicit while the switch is off, taken
        # down…) drop out of the library like everywhere else in the app
        return exclude_explicit(Story.objects.filter(bookmarked_by__user=self.request.user), self.request.user)

    def list(self, request, *args, **kwargs):
        from django.db.models import Max
        from apps.chapters.models import Chapter
        from .models import UserStoryInteraction

        qs        = self.get_queryset()
        story_ids = list(qs.values_list('id', flat=True))

        # Latest published chapter timestamp per story (single query)
        latest_chapter_map = dict(
            Chapter.objects.filter(story_id__in=story_ids, is_published=True)
            .values('story_id')
            .annotate(latest=Max('updated_at'))
            .values_list('story_id', 'latest')
        )

        # User's last_seen per story (single query)
        last_seen_map = dict(
            UserStoryInteraction.objects.filter(
                user=request.user, story_id__in=story_ids
            ).values_list('story_id', 'last_seen')
        )

        serializer = self.get_serializer(qs, many=True)
        data       = list(serializer.data)

        for item in data:
            sid            = item['id']
            latest_chap_at = latest_chapter_map.get(sid)
            last_seen_at   = last_seen_map.get(sid)

            if latest_chap_at and last_seen_at:
                item['has_update'] = latest_chap_at > last_seen_at
            elif latest_chap_at and not last_seen_at:
                # User bookmarked but never opened — treat any chapter as new
                item['has_update'] = True
            else:
                item['has_update'] = False

        return Response(data)


class UpdateReadingProgressView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, slug):
        story = get_object_or_404(Story, slug=slug)
        progress, _ = ReadingProgress.objects.get_or_create(user=request.user, story=story)
        progress.last_chapter   = request.data.get('last_chapter', progress.last_chapter)
        progress.last_paragraph = request.data.get('last_paragraph', progress.last_paragraph)
        progress.save()
        return Response({'detail': 'Progress saved.'})


class RateStoryView(generics.CreateAPIView):
    serializer_class   = RatingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        story = get_object_or_404(Story, slug=self.kwargs['slug'])
        Rating.objects.filter(user=self.request.user, story=story).delete()
        serializer.save(user=self.request.user, story=story)


class ReportStoryView(APIView):
    """POST /api/stories/<slug>/report/
    Reader reports a story: { "reason": "...", "details": "...", "chapter_number": 3 }
    Anonymous reports are allowed — the app stores require a working
    report mechanism for all users."""
    permission_classes = [permissions.AllowAny]

    def post(self, request, slug):
        from .models import ContentReport
        story = get_object_or_404(Story, slug=slug)

        reason = (request.data.get('reason') or '').strip()
        valid  = {c for c, _ in ContentReport.REASON_CHOICES}
        if reason not in valid:
            return Response(
                {'detail': 'reason must be one of: ' + ', '.join(sorted(valid))},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            raw = request.data.get('chapter_number')
            chapter_number = int(raw) if raw not in (None, '') else None
        except (TypeError, ValueError):
            chapter_number = None

        ContentReport.objects.create(
            story=story,
            chapter_number=chapter_number,
            reporter=request.user if request.user.is_authenticated else None,
            reason=reason,
            details=(request.data.get('details') or '').strip()[:2000],
        )

        # Alert CEs so reports get human eyes quickly (best effort)
        try:
            from django.contrib.auth import get_user_model
            from apps.notifications.services import create_notification
            for ce in get_user_model().objects.filter(role='ce')[:5]:
                create_notification(
                    ce, 'content_report',
                    f'Content report on "{story.title}" ({reason}) — review required.',
                )
        except Exception:
            pass

        return Response(
            {'ok': True,
             'detail': 'Thank you — your report has been received and will be '
                       'reviewed by our editorial team.'},
            status=status.HTTP_201_CREATED,
        )


class GenreListView(generics.ListAPIView):
    """GET /api/stories/genres/ — active genres with nested subgenres."""
    serializer_class = GenreSerializer
    queryset         = Genre.objects.filter(is_active=True).prefetch_related('subgenres')
    pagination_class = None


class SubgenreListView(generics.ListAPIView):
    """GET /api/stories/subgenres/?genre=<slug> — subgenres for a specific genre."""
    pagination_class = None

    def get(self, request, *args, **kwargs):
        from .models import Subgenre
        from .serializers import SubgenreSerializer
        genre_slug = request.query_params.get('genre')
        qs = Subgenre.objects.select_related('genre').all()
        if genre_slug:
            qs = qs.filter(genre__slug=genre_slug)
        return Response(SubgenreSerializer(qs, many=True).data)


class TagListView(generics.ListAPIView):
    """GET /api/stories/tags/?genre=<slug> — tropes/tags, optionally filtered by genre."""
    serializer_class = TagSerializer
    pagination_class = None

    def get_queryset(self):
        genre_slug = self.request.query_params.get('genre')
        qs = Tag.objects.select_related('genre').all()
        if genre_slug:
            qs = qs.filter(genre__slug=genre_slug)
        return qs


class PromoBannersView(APIView):
    # \"\"\"GET /api/stories/banners/\"\"\"
    permission_classes = [permissions.AllowAny]
 
    def get(self, request):
        from django.db.models import Q
        from django.utils import timezone
        now = timezone.now()
        banners = list(PromoBanner.objects.filter(is_active=True)
                       .filter(Q(starts_at__isnull=True) | Q(starts_at__lte=now))
                       .filter(Q(ends_at__isnull=True) | Q(ends_at__gt=now)))
        # A banner for a book the app hides (explicit while the switch is off,
        # taken down…) is left out like the book itself
        slugs = {b.slug for b in banners if b.slug}
        if slugs:
            visible = set(published_stories(request.user).filter(slug__in=slugs).values_list('slug', flat=True))
            banners = [b for b in banners if not b.slug or b.slug in visible]
        if not banners:
            # Fallback hardcoded
            return Response([
                {'id': 1, 'title': 'New Arrivals This Week',
                 'image': None, 'slug': '', 'color': '#C15F3C'},
                {'id': 2, 'title': 'Top Romance Picks',
                 'image': None, 'slug': '', 'color': '#6B3FA0'},
                {'id': 3, 'title': 'African Bestsellers',
                 'image': None, 'slug': '', 'color': '#1B5E20'},
            ])
        serializer = PromoBannerSerializer(banners, many=True,
                                           context={'request': request})
        return Response(serializer.data)

class LibraryBannerView(APIView):
    """GET /api/stories/library-banner/ — stories pinned to the library screen carousel."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        qs = list(published_stories(self.request.user).filter(is_library_banner=True).order_by('-created_at')[:5])
        if not qs:
            qs = list(published_stories(self.request.user).order_by('-total_views')[:5])
        serializer = StoryListSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)


# class PromoBannersView(APIView):
#     # \"\"\"GET /api/stories/banners/ — promotional banners for home carousel\"\"\"
#     permission_classes = [permissions.AllowAny]
 
#     def get(self, request):
#         # Hardcoded for now — replace with DB model when ready
#         banners = [
#             {
#                 'id':    1,
#                 'image': None,   # or absolute URL to banner image
#                 'title': 'New Arrivals This Week',
#                 'slug':  '',     # story slug to navigate to on tap
#                 'color': '#C15F3C',
#             },
#             {
#                 'id':    2,
#                 'image': None,
#                 'title': 'Top Romance Picks',
#                 'slug':  '',
#                 'color': '#6B3FA0',
#             },
#             {
#                 'id':    3,
#                 'image': None,
#                 'title': 'African Bestsellers',
#                 'slug':  '',
#                 'color': '#1B5E20',
#             },
#         ]
#         return Response(banners)


 
 
class BookRequestView(APIView):
    # \"\"\"POST /api/stories/request/\"\"\"
    permission_classes = [permissions.AllowAny]
 
    def post(self, request):
        title  = request.data.get('title', '').strip()
        author = request.data.get('author', '').strip()
        if not title:
            return Response({'detail': 'title required'},
                            status=status.HTTP_400_BAD_REQUEST)
        BookRequest.objects.create(
            title=title,
            author=author,
            requested_by=request.user if request.user.is_authenticated else None,
        )
        return Response({'detail': 'Request received. Thank you!'})

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser


# ── Story Characters ───────────────────────────────────────────────────────────

class StoryCharactersView(APIView):
    """
    GET  /api/stories/<slug>/characters/  — list characters (public)
    POST /api/stories/<slug>/characters/  — add a character (author only, multipart)
    """
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.request.method == 'GET':
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get(self, request, slug):
        story = get_object_or_404(Story, slug=slug)
        chars = story.story_characters.all()
        return Response(StoryCharacterSerializer(chars, many=True, context={'request': request}).data)

    def post(self, request, slug):
        story = get_object_or_404(Story, slug=slug, author=request.user)
        serializer = StoryCharacterSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save(story=story)
        return Response(serializer.data, status=201)


class StoryCharacterDetailView(APIView):
    """
    PATCH  /api/stories/<slug>/characters/<pk>/  — update a character (author only, multipart)
    DELETE /api/stories/<slug>/characters/<pk>/  — delete a character (author only)
    """
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [permissions.IsAuthenticated]

    def _get_character(self, slug, pk, user):
        return get_object_or_404(StoryCharacter, pk=pk, story__slug=slug, story__author=user)

    def patch(self, request, slug, pk):
        char = self._get_character(slug, pk, request.user)
        serializer = StoryCharacterSerializer(
            char, data=request.data, partial=True, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, slug, pk):
        char = self._get_character(slug, pk, request.user)
        if char.image:
            char.image.delete(save=False)
        char.delete()
        return Response(status=204)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def apply_for_contract(request, slug):
    """
    POST /api/stories/<slug>/apply-contract/
    Author manually applies for a contract once their story hits threshold.
    """
    from django.shortcuts import get_object_or_404
    from apps.chapters.models import Chapter

    story = get_object_or_404(Story, slug=slug, author=request.user)

    # KYC must be approved before a contract can be applied for
    from apps.users.models import AuthorKYC
    try:
        kyc = AuthorKYC.objects.get(user=request.user)
        if kyc.status != AuthorKYC.STATUS_APPROVED:
            status_msg = {
                AuthorKYC.STATUS_PENDING:  'Your identity verification is still under review. Please wait for it to be approved before applying.',
                AuthorKYC.STATUS_REJECTED: 'Your identity verification was rejected. Please update and resubmit your KYC before applying.',
            }.get(kyc.status, 'Your identity verification is not yet approved.')
            return Response({'detail': status_msg}, status=400)
    except AuthorKYC.DoesNotExist:
        return Response(
            {'detail': 'You must complete identity verification (KYC) before applying for a contract. Go to your dashboard to submit your details.'},
            status=400,
        )

    if not story.contract_eligible:
        return Response(
            {'detail': 'This story has not yet reached the chapter threshold.'},
            status=400,
        )
    if story.contract_status != 'none':
        return Response(
            {'detail': 'A contract application already exists for this story.'},
            status=400,
        )

    # ── SE selection ─────────────────────────────────────────────────────────
    # Three modes the author can pass in the request body:
    #   se_selection = "code"   → editor_code field required (existing flow)
    #   se_selection = "choose" → se_id field required (author picks from list)
    #   se_selection = "random" → platform auto-assigns the SE with fewest authors
    # If se_selection is omitted and the author already has an SE link, use it.
    from apps.editorial.models import ContractApplication, AuthorEditorLink
    from apps.editorial.views import _link_author_to_se

    author       = request.user
    se_selection = request.data.get('se_selection', '').strip()
    assigned_se  = None

    if se_selection == 'code':
        editor_code = request.data.get('editor_code', '').strip()
        if not editor_code:
            return Response({'detail': 'editor_code is required when se_selection is "code".'}, status=400)
        link, error = AuthorEditorLink.link_by_code(author, editor_code)
        if error:
            return Response({'detail': error}, status=400)
        assigned_se = link.assigned_se

    elif se_selection == 'choose':
        se_id = request.data.get('se_id')
        if not se_id:
            return Response({'detail': 'se_id is required when se_selection is "choose".'}, status=400)
        from django.contrib.auth import get_user_model
        _User = get_user_model()
        chosen_se = get_object_or_404(_User, pk=se_id, role='se')
        link, assigned_se = _link_author_to_se(
            author, chosen_se, AuthorEditorLink.LINK_CHOSEN,
            notes=f'Author selected {chosen_se.username} during contract application.',
        )

    elif se_selection in ('random', 'auto', ''):
        # If author already has an SE, keep it; otherwise auto-assign
        try:
            existing = AuthorEditorLink.objects.select_related('assigned_se').get(author=author)
            assigned_se = existing.assigned_se
        except AuthorEditorLink.DoesNotExist:
            link, assigned_se = _link_author_to_se(
                author, None, AuthorEditorLink.LINK_AUTO,
                notes='Auto-assigned at contract application (author chose random).',
            )
    else:
        return Response(
            {'detail': 'se_selection must be "code", "choose", or "random".'},
            status=400,
        )

    # Send the first <threshold> chapters (by number) to the SE queue — the
    # same 10 as before. Authors may have written more by now (there's no
    # chapter limit); those, and anything added while the application is in
    # review, stay drafts and keep being editable.
    from apps.stories.models import PlatformSettings
    threshold = story.review_threshold_override or PlatformSettings.get_threshold()
    review_ids = list(
        Chapter.objects.filter(story=story)
        .order_by('chapter_number')
        .values_list('pk', flat=True)[:threshold]
    )
    Chapter.objects.filter(
        pk__in=review_ids,
        status__in=[Chapter.STATUS_DRAFT, Chapter.STATUS_SUBMITTED],
    ).update(status=Chapter.STATUS_PENDING_REVIEW)

    # ── Create ContractApplication and lock the story ──────────────────────
    ContractApplication.objects.get_or_create(
        story=story,
        defaults={
            'author':      author,
            'assigned_se': assigned_se,
            'status':      ContractApplication.STATUS_PENDING,
        }
    )

    Story.objects.filter(pk=story.pk).update(contract_status='under_review')

    try:
        from apps.notifications.services import on_contract_applied
        on_contract_applied(author, story)
    except Exception:
        pass

    return Response({
        'status':          'applied',
        'contract_status': 'under_review',
        'assigned_se':     assigned_se.username if assigned_se else None,
    })


# ── Update Calendar ────────────────────────────────────────────────────────────

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def story_update_calendar(request, slug):
    """GET /api/stories/<slug>/update-calendar/?year=&month=
    Returns published-chapter dates and weekly target stats for the given month.
    Accessible by the story author and their assigned SE.
    """
    import calendar as cal_mod
    from datetime import date, timedelta
    from apps.chapters.models import Chapter

    story = get_object_or_404(Story, slug=slug)

    user = request.user
    is_author = story.author == user
    is_se = False
    if not is_author:
        try:
            from apps.editorial.models import AuthorEditorLink
            AuthorEditorLink.objects.get(author=story.author, assigned_se=user)
            is_se = True
        except Exception:
            pass
    if not is_author and not is_se:
        return Response({'detail': 'Not authorized.'}, status=403)

    now = date.today()
    try:
        year  = int(request.query_params.get('year',  now.year))
        month = int(request.query_params.get('month', now.month))
        if not (1 <= month <= 12):
            raise ValueError
    except (TypeError, ValueError):
        return Response({'detail': 'Invalid year/month.'}, status=400)

    chapters_qs = story.chapters.filter(
        is_published=True,
        created_at__year=year,
        created_at__month=month,
    ).values('id', 'chapter_number', 'title', 'created_at')

    day_map = {}
    for ch in chapters_qs:
        d = ch['created_at'].date().isoformat()
        day_map.setdefault(d, []).append({
            'id':             ch['id'],
            'chapter_number': ch['chapter_number'],
            'title':          ch['title'],
        })

    first_day = date(year, month, 1)
    last_day  = date(year, month, cal_mod.monthrange(year, month)[1])
    target    = story.chapters_per_week or 0

    weeks = []
    cur = first_day - timedelta(days=first_day.weekday())
    while cur <= last_day:
        w_start = cur
        w_end   = cur + timedelta(days=6)
        published = sum(
            1 for d_str in day_map
            if w_start <= date.fromisoformat(d_str) <= w_end
        )
        weeks.append({
            'start':     w_start.isoformat(),
            'end':       w_end.isoformat(),
            'published': published,
            'target':    target,
            'met':       target > 0 and published >= target,
        })
        cur += timedelta(weeks=1)

    total_published = sum(len(v) for v in day_map.values())
    weeks_in_month  = len(weeks)
    month_target    = target * weeks_in_month

    return Response({
        'story': {
            'slug':              story.slug,
            'title':             story.title,
            'chapters_per_week': story.chapters_per_week,
            'update_schedule':   story.update_schedule,
        },
        'year':  year,
        'month': month,
        'published_dates': list(day_map.keys()),
        'day_map':         {d: v for d, v in day_map.items()},
        'weeks':           weeks,
        'month_summary': {
            'published': total_published,
            'target':    month_target,
            'met':       month_target > 0 and total_published >= month_target,
        },
    })


# ── Home Section Views ─────────────────────────────────────────────────────────

from datetime import date, timedelta
from django.db.models import Q, Sum
from django.utils.timezone import now
from .models import FeaturedAuthor, StoryDailyStats, UserStoryInteraction
from .serializers import FeaturedAuthorSerializer


class ShortStoriesView(generics.ListAPIView):
    """GET /api/stories/short-stories/
    Stories with a target word count of 50,000–80,000 (the short-story tier
    authors select at creation time), ordered by rating then views."""
    serializer_class = StoryListSerializer

    def get_queryset(self):
        from .ranking import rotate
        qs = published_stories(self.request.user)\
            .filter(target_word_count='50,000 – 80,000')
        return with_shelf('short-stories', rotate(qs, self.request, 'short-stories'), self.request.user)


class NewArrivalsView(generics.ListAPIView):
    """GET /api/stories/new-arrivals/
    Stories published in the last 30 days, newest first."""
    serializer_class = StoryListSerializer

    def get_queryset(self):
        cutoff = now() - timedelta(days=30)
        qs = published_stories(self.request.user)\
            .filter(published_at__gte=cutoff)\
            .order_by('-published_at')
        return with_shelf('new-arrivals', qs, self.request.user)


class RecommendedForYouView(generics.ListAPIView):
    """GET /api/stories/recommended/
    Personalised feed based on user interaction history and preferred genres.
    Falls back to trending for unauthenticated users."""
    serializer_class   = StoryListSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        user = self.request.user
        qs   = published_stories(self.request.user)

        if user.is_authenticated:
            # Genres from stories the user has actually interacted with
            interacted_genre_ids = Story.objects.filter(
                user_interactions__user=user,
                genre__isnull=False,
            ).values_list('genre_id', flat=True).distinct()

            # Genres from the user's saved preferences
            preferred_slugs    = getattr(user, 'preferred_genres', []) or []
            preferred_genre_ids = Genre.objects.filter(
                slug__in=preferred_slugs
            ).values_list('id', flat=True)

            all_genre_ids = list(set(list(interacted_genre_ids) + list(preferred_genre_ids)))

            # Exclude stories the user has already fully read
            read_story_ids = UserStoryInteraction.objects.filter(
                user=user, completed=True
            ).values_list('story_id', flat=True)

            if all_genre_ids:
                qs = qs.filter(genre_id__in=all_genre_ids).exclude(id__in=read_story_ids)
            else:
                qs = qs.exclude(id__in=read_story_ids)

            from .ranking import rotate
            return with_shelf('recommended', rotate(qs, self.request, 'recommended', 20, tail=0)[:20], user)

        from .ranking import rotate
        return with_shelf('recommended', rotate(qs, self.request, 'recommended', 20, tail=0)[:20], user)


class FreeDiscountView(generics.ListAPIView):
    """GET /api/stories/free-discount/
    Stories that are permanently free (is_free_download) or temporarily free
    (free_until is in the future), ordered by free window expiry then recency."""
    serializer_class = StoryListSerializer

    def get_queryset(self):
        qs = published_stories(self.request.user).filter(
            Q(free_until__gt=now()) | Q(is_free_download=True)
        ).order_by('-free_until', '-created_at')
        return qs


class RankingsView(generics.ListAPIView):
    """GET /api/stories/rankings/?period=daily|weekly|monthly|all-time
    Returns top 50 stories ranked by views in the requested window.
    Daily/weekly/monthly use StoryDailyStats aggregates; all-time uses total_views."""
    serializer_class = StoryListSerializer

    def get_queryset(self):
        period = self.request.query_params.get('period', 'all-time')
        qs     = published_stories(self.request.user)

        if period == 'all-time':
            qs = qs.order_by('-total_views')
        else:
            today = date.today()
            if period == 'daily':
                cutoff = today
            elif period == 'weekly':
                cutoff = today - timedelta(days=7)
            else:  # monthly
                cutoff = today - timedelta(days=30)

            qs = qs.annotate(
                period_views=Sum(
                    'daily_stats__views',
                    filter=Q(daily_stats__date__gte=cutoff),
                )
            ).order_by('-period_views', '-total_views')

        return with_shelf('ranking', qs[:50], self.request.user)


class AuthorSpotlightView(APIView):
    """GET /api/stories/author-spotlight/
    Returns the active FeaturedAuthor with their top 5 published stories."""

    def get(self, request):
        featured = FeaturedAuthor.objects.filter(is_active=True)\
                                         .select_related('user')\
                                         .first()
        if not featured:
            return Response({'detail': 'No featured author.'}, status=404)
        serializer = FeaturedAuthorSerializer(featured, context={'request': request})
        return Response(serializer.data)


class ExploreTabView(APIView):
    """GET /api/stories/explore-tab/<tab>/
    Structured content for each genre tab on the Discover page.

    Supported tabs:
      werewolf | billionaire | suspense  →  sections layout  (5 named sections)
      for-her  | for-him                 →  sections layout  (gender-filtered)
      short-fics                         →  genre-grid layout (stories grouped by tag)
      ranking                            →  ranking layout   (ordered list, ?period=)
    """
    permission_classes = [permissions.AllowAny]

    # Tag slugs used to scope genre tabs
    _TAG_MAP = {
        'werewolf':    ['werewolf', 'alpha', 'luna', 'alpha-male', 'shifter', 'supernatural', 'paranormal'],
        'billionaire': ['billionaire', 'ceo-office', 'tycoon', 'ceo', 'CEO', 'arranged-marriage', 'royal-family'],
        'suspense':    ['suspense-horror', 'thriller', 'mystery', 'horror', 'suspense', 'mystery-thriller'],
    }

    # Short Fics sub-genre groupings: (slug, emoji, tag_slugs_to_match)
    _SHORT_FICS_GROUPS = [
        ('romance',       'Romance',            '❤️',  ['romance', 'romance-bxg', 'romance-bxb', 'bxg']),
        ('family-drama',  'Family Drama',        '😮',  ['family-drama', 'family', 'family-emotions', 'drama']),
        ('reborn',        'Reborn / After Death','🔁',  ['reborn', 'reborn-after-death', 'second-chance', 'rebirth', 'after-death']),
        ('werewolf',      "Werewolf's World",    '🐺',  ['werewolf', 'alpha', 'luna']),
        ('mafia',         'Mafia',               '🔪',  ['mafia', 'crime', 'mob']),
        ('revenge',       'Revenge',             '🩸',  ['revenge', 'betrayal', 'abuse', 'abuse-bully']),
    ]

    # ── helpers ──────────────────────────────────────────────────────────────

    def _sl(self, qs, request, limit=8):
        return StoryListSerializer(
            qs[:limit], many=True, context={'request': request}
        ).data

    def _serialize_groups(self, groups, request):
        """Serialize several lists of stories with ONE batched serializer
        pass (stories shared between lists are serialized once), keeping each
        list's order. Returns the lists as serialized dicts."""
        unique = {}
        for group in groups:
            for story in group:
                unique.setdefault(story.pk, story)
        data = StoryListSerializer(
            list(unique.values()), many=True, context={'request': request}
        ).data
        by_pk = {row['id']: row for row in data}
        return [[by_pk[story.pk] for story in group] for group in groups]

    def _finish_sections(self, sections, request):
        """Fill in 'featured'/'stories' for sections built by _make_section
        (or the short-fics grid), serializing every story in one pass."""
        groups = self._serialize_groups([sec.pop('_items') for sec in sections], request)
        for sec, rows in zip(sections, groups):
            if sec.pop('_hero'):
                sec['featured'], sec['stories'] = rows[0], rows[1:]
            else:
                sec['featured'], sec['stories'] = None, rows
        return sections

    def _promoted_tab(self, tab, request):
        """If active promotions exist for this tab, return a full-replace response."""
        qs = _promoted_qs(tab, request.user)
        if qs is None:
            return None
        items = list(qs[:20])
        if not items:
            return None
        rows, = self._serialize_groups([items], request)
        return Response({
            'tab':      tab,
            'layout':   'promoted',
            'promoted': True,
            'featured': rows[0],
            'stories':  rows[1:],
        })

    def _pinned_ids(self, tab, section):
        """Ordered story PKs for this tab/section: the Promotion team's live
        placements, then pins by the CE/SE."""
        try:
            from apps.promotion.models import live_story_ids
            team = live_story_ids(f'explore:{tab}:{section}')
        except Exception:
            team = []
        return team + [i for i in self._pins_only(tab, section) if i not in team]

    def _pins_only(self, tab, section):
        try:
            from django.db.models import Q
            from django.utils import timezone
            from apps.editorial.models import ExploreTabPin
            now = timezone.now()
            return list(
                ExploreTabPin.objects
                .filter(tab=tab, section=section, is_active=True)
                .filter(Q(starts_at__isnull=True) | Q(starts_at__lte=now))
                .filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))
                .order_by('order', '-pinned_at')
                .values_list('story_id', flat=True)
            )
        except Exception:
            return []

    def _make_section(self, name, qs, request, limit=8, slug=None, display='hero', tab=None):
        """
        display values:
          'hero'      → first story is featured hero card, rest go in stories row
          'row'       → all stories in horizontal scroll row (no hero card)
          'hero-list' → all stories in vertical list with desc/views/tag

        If tab is provided, pinned stories are prepended to the section.
        """
        sec_slug = slug or name.lower().replace(' ', '-')

        # Prepend CE/SE-pinned stories when a tab context is given
        pinned_pks = []
        if tab:
            pinned_pks = self._pinned_ids(tab, sec_slug)
            if pinned_pks:
                # Pinned books pass the same gate as everything else in the app:
                # no drafts, nothing explicit while the switch is off, nothing
                # taken down or by a banned author (exclude_explicit)
                visible = set(published_stories(request.user).filter(pk__in=pinned_pks)
                              .values_list('pk', flat=True))
                pinned_pks = [pk for pk in pinned_pks if pk in visible]

        # The rest: ranked and rotated for this reader (apps/stories/ranking.py)
        from .ranking import rotate
        algo = [s for s in rotate(qs.exclude(pk__in=pinned_pks), request, f'{tab or "home"}:{sec_slug}',
                                  limit=limit, tail=0)][:limit]
        if pinned_pks:
            by_id = {s.pk: s for s in Story.objects.filter(pk__in=pinned_pks)
                     .select_related('genre').prefetch_related('tags')}
            items = ([by_id[pk] for pk in pinned_pks if pk in by_id] + algo)[:limit]
        else:
            items = algo
        if not items:
            return None
        # Serialized later, together with the tab's other sections, by
        # _finish_sections.
        return {
            'name':    name,
            'slug':    sec_slug,
            'display': display,
            '_items':  items,
            '_hero':   display not in ('row', 'hero-list'),
        }

    # ── main dispatch ─────────────────────────────────────────────────────────

    def get(self, request, tab):
        # Full replace with SE-promoted stories when active promotions exist
        promoted_response = self._promoted_tab(tab, request)
        if promoted_response is not None:
            return promoted_response

        qs = published_stories(self.request.user)

        if tab == 'short-fics':
            return self._short_fics(request, qs)
        if tab == 'ranking':
            return self._ranking(request, qs)
        if tab == 'for-her':
            return self._gender_tab(request, qs, 'female', 'for-her')
        if tab == 'for-him':
            return self._gender_tab(request, qs, 'male', 'for-him')
        if tab == 'suspense':
            return self._suspense_tab(request, qs)
        if tab in self._TAG_MAP:
            return self._genre_tab(request, qs, tab)
        return Response({'error': f'Unknown tab: {tab}'}, status=400)

    # ── short-fics: group short stories by sub-genre tag ─────────────────────

    def _short_fics(self, request, qs):
        short_qs = qs.filter(target_word_count='50,000 – 80,000')
        sections = []

        for slug, display_name, emoji, tag_slugs in self._SHORT_FICS_GROUPS:
            stories = short_qs.filter(
                tags__slug__in=tag_slugs
            ).distinct().order_by('-total_views')

            if not stories.exists():
                # Fallback: name-based match
                q = Q()
                for ts in tag_slugs[:2]:
                    q |= Q(tags__name__icontains=ts.replace('-', ' '))
                stories = short_qs.filter(q).distinct().order_by('-total_views')

            if not stories.exists():
                continue

            from .ranking import rotate
            sections.append({
                'name':   display_name,
                'emoji':  emoji,
                '_items': rotate(stories, request, f'short-fics:{slug}', limit=9, tail=0)[:9],
                '_hero':  True,
            })

        return Response({'tab': 'short-fics', 'layout': 'genre-grid',
                         'sections': self._finish_sections(sections, request)})

    # ── genre tabs (werewolf, billionaire, suspense) ──────────────────────────

    def _genre_tab(self, request, qs, tab):
        tag_slugs = self._TAG_MAP[tab]
        # Match stories tagged with these slugs OR filed under the matching genre
        # (genre name is matched case-insensitively so "Werewolf" == "werewolf")
        gqs = qs.filter(
            Q(tags__slug__in=tag_slugs) | Q(genre__name__iexact=tab)
        ).distinct()

        cutoff = now() - timedelta(days=60)

        just_for_you = gqs.filter(Q(is_featured=True) | Q(is_editors_pick=True)).order_by('-total_views')
        if not just_for_you.exists():
            just_for_you = gqs.order_by('-total_views')

        fresh = gqs.filter(published_at__gte=cutoff).order_by('-published_at')
        if not fresh.exists():
            fresh = gqs.order_by('-published_at')

        rolling = gqs.filter(status='ongoing').order_by('-total_views')
        shorts  = gqs.filter(target_word_count='50,000 – 80,000').order_by('-total_views')
        classics = gqs.filter(Q(is_completed=True) | Q(status='completed')).order_by('-total_views')

        sections = [s for s in [
            self._make_section('Just Your Style',        just_for_you, request, slug='just-your-style',   tab=tab),
            self._make_section('Fresh Reads',            fresh,        request, slug='fresh-reads',        tab=tab),
            self._make_section('Still Rolling Out',      rolling,      request, slug='still-rolling-out',  tab=tab),
            self._make_section('Dive into These Shorts', shorts,       request, slug='short-fics',         tab=tab),
            self._make_section('Completed Classics',     classics,     request, slug='completed-classics', tab=tab),
        ] if s]

        return Response({'tab': tab, 'layout': 'sections',
                         'sections': self._finish_sections(sections, request)})

    # ── suspense/horror ──────────────────────────────────────────────────────

    def _suspense_tab(self, request, qs):
        tag_slugs = self._TAG_MAP['suspense']
        gqs       = qs.filter(tags__slug__in=tag_slugs).distinct()

        cutoff   = now() - timedelta(days=60)

        editors  = gqs.filter(is_editors_pick=True).order_by('-total_views')
        if not editors.exists():
            editors = gqs.filter(is_featured=True).order_by('-total_views')

        ends     = gqs.filter(Q(is_completed=True) | Q(status='completed')).order_by('-total_views')
        fresh    = gqs.filter(published_at__gte=cutoff).order_by('-published_at')
        if not fresh.exists():
            fresh = gqs.order_by('-published_at')

        trending = gqs.order_by('-total_views')

        # Stars of Tomorrow: newer, less-known stories with some traction
        stars    = gqs.filter(
            is_featured=False, is_editors_pick=False
        ).order_by('-published_at', '-total_views')
        if not stars.exists():
            stars = gqs.order_by('-published_at')

        sections = [s for s in [
            self._make_section("Editor's Picks",    editors,  request, slug='editors-picks',    display='row',       limit=10, tab='suspense'),
            self._make_section('The Ends',           ends,     request, slug='the-ends',          display='row',       limit=10, tab='suspense'),
            self._make_section('Fresh Drops',        fresh,    request, slug='fresh-drops',       display='row',       limit=10, tab='suspense'),
            self._make_section('Trending Up',        trending, request, slug='trending-up',       display='row',       limit=10, tab='suspense'),
            self._make_section('Stars of Tomorrow',  stars,    request, slug='stars-of-tomorrow', display='hero-list', limit=8,  tab='suspense'),
        ] if s]

        return Response({'tab': 'suspense', 'layout': 'sections',
                         'sections': self._finish_sections(sections, request)})

    # ── for-her / for-him ─────────────────────────────────────────────────────

    def _gender_tab(self, request, qs, gender, tab):
        gqs = qs.filter(gender=gender)
        if not gqs.exists():
            gqs = qs  # graceful fallback

        cutoff = now() - timedelta(days=60)

        picks = gqs.filter(Q(is_featured=True) | Q(is_editors_pick=True)).order_by('-total_views')
        if not picks.exists():
            picks = gqs.order_by('-total_views')

        fresh    = gqs.filter(published_at__gte=cutoff).order_by('-published_at')
        if not fresh.exists():
            fresh = gqs.order_by('-published_at')

        classics = gqs.filter(Q(is_completed=True) | Q(status='completed')).order_by('-total_views')

        sections = [s for s in [
            self._make_section('Picks for You',      picks,    request, slug='picks-for-you',      tab=tab),
            self._make_section('Fresh Releases',     fresh,    request, slug='fresh-releases',     tab=tab),
            self._make_section('Completed Classics', classics, request, slug='completed-classics', tab=tab),
        ] if s]

        return Response({'tab': tab, 'layout': 'sections',
                         'sections': self._finish_sections(sections, request)})

    # ── ranking ───────────────────────────────────────────────────────────────

    def _ranking(self, request, qs):
        week_ago = now() - timedelta(days=7)

        daily_qs   = qs.filter(published_at__gte=week_ago).order_by('-published_at')
        rising_qs  = qs.filter(published_at__gte=week_ago).order_by('-total_views', '-published_at')
        must_read_qs = qs.filter(
            Q(is_featured=True) | Q(is_editors_pick=True)
        ).order_by('-total_views')
        if not must_read_qs.exists():
            must_read_qs = qs.order_by('-total_views')
        popularity_qs = qs.order_by('-total_views', '-total_likes')
        short_qs      = qs.filter(target_word_count='50,000 – 80,000').order_by('-total_views')

        daily, rising, must_read, popularity, short = self._serialize_groups([
            list(daily_qs[:5]), list(rising_qs[:5]),
            list(must_read_qs[:5]), list(popularity_qs[:5]), list(short_qs[:10]),
        ], request)
        return Response({
            'tab':    'ranking',
            'layout': 'ranking',
            'new_releases': {
                'daily':  daily,
                'rising': rising,
            },
            'most_read': {
                'must_read':  must_read,
                'popularity': popularity,
            },
            'short_stories': short,
        })


class RankingSectionView(APIView):
    """GET /api/stories/ranking-section/?section=new-releases&filter=daily&page=1
    Paginated list for the Ranking tab "More" screen.
    section: new-releases | most-read
    filter:  daily | rising  (for new-releases)
             must-read | popularity  (for most-read)
    """
    permission_classes = [permissions.AllowAny]

    _PAGE_SIZE = 20

    def get(self, request):
        section     = request.query_params.get('section', 'new-releases')
        filter_type = request.query_params.get('filter', 'daily')
        page        = max(int(request.query_params.get('page', 1)), 1)

        qs       = published_stories(self.request.user)
        week_ago = now() - timedelta(days=7)

        if section == 'new-releases':
            if filter_type == 'rising':
                qs = qs.filter(published_at__gte=week_ago).order_by('-total_views', '-published_at')
            else:  # daily
                qs = qs.filter(published_at__gte=week_ago).order_by('-published_at')
        else:  # most-read
            if filter_type == 'popularity':
                qs = qs.order_by('-total_views', '-total_likes')
            else:  # must-read
                base = qs.filter(Q(is_featured=True) | Q(is_editors_pick=True)).order_by('-total_views')
                qs   = base if base.exists() else qs.order_by('-total_views')

        total = qs.count()
        start = (page - 1) * self._PAGE_SIZE
        end   = start + self._PAGE_SIZE

        return Response({
            'section':  section,
            'filter':   filter_type,
            'page':     page,
            'has_next': end < total,
            'results':  StoryListSerializer(qs[start:end], many=True, context={'request': request}).data,
        })


class GenreTabSectionView(APIView):
    """GET /api/stories/genre-section/?tab=for-her&section=picks-for-you&page=1
    Paginated "More" list for any section inside a genre/gender tab page.
    tab:     for-her | for-him | werewolf | billionaire | suspense
    section: picks-for-you | fresh-releases | completed-classics |
             just-your-style | fresh-reads | still-rolling-out | short-fics
    """
    permission_classes = [permissions.AllowAny]

    _PAGE_SIZE = 20

    # Must stay in sync with ExploreTabView._TAG_MAP — the "View All" list has
    # to cover at least every story the tab page itself can show.
    _TAG_MAP = ExploreTabView._TAG_MAP

    def get(self, request):
        tab     = request.query_params.get('tab', '')
        section = request.query_params.get('section', '')
        page    = max(int(request.query_params.get('page', 1)), 1)

        qs       = published_stories(self.request.user)
        cutoff   = now() - timedelta(days=60)

        # ── scope by tab ─────────────────────────────────────────────────────
        if tab == 'for-her':
            scoped = qs.filter(gender='female')
            qs     = scoped if scoped.exists() else qs
        elif tab == 'for-him':
            scoped = qs.filter(gender='male')
            qs     = scoped if scoped.exists() else qs
        elif tab in self._TAG_MAP:
            # Same scoping as ExploreTabView._genre_tab: tag OR genre-name match
            qs = qs.filter(
                Q(tags__slug__in=self._TAG_MAP[tab]) | Q(genre__name__iexact=tab)
            ).distinct()

        # ── scope by section ─────────────────────────────────────────────────
        if section in ('picks-for-you', 'just-your-style'):
            base = qs.filter(Q(is_featured=True) | Q(is_editors_pick=True)).order_by('-rank_score', '-total_views')
            qs   = base if base.exists() else qs.order_by('-rank_score', '-total_views')
        elif section in ('fresh-releases', 'fresh-reads', 'fresh-drops'):
            base = qs.filter(published_at__gte=cutoff).order_by('-published_at')
            qs   = base if base.exists() else qs.order_by('-published_at')
        elif section == 'still-rolling-out':
            base = qs.filter(status='ongoing').order_by('-rank_score', '-total_views')
            qs   = base if base.exists() else qs.order_by('-rank_score', '-total_views')
        elif section == 'trending-up':
            qs = qs.order_by('-rank_score', '-total_views')
        elif section in ('completed-classics', 'the-ends'):
            qs = qs.filter(Q(is_completed=True) | Q(status='completed')).order_by('-rank_score', '-total_views')
        elif section == 'editors-picks':
            base = qs.filter(is_editors_pick=True).order_by('-rank_score', '-total_views')
            qs   = base if base.exists() else qs.filter(is_featured=True).order_by('-rank_score', '-total_views')
            if not qs.exists():
                qs = published_stories(self.request.user).filter(tags__slug__in=self._TAG_MAP.get(tab, [])).distinct().order_by('-rank_score', '-total_views')
        elif section == 'stars-of-tomorrow':
            base = qs.filter(is_featured=False, is_editors_pick=False).order_by('-published_at', '-total_views')
            qs   = base if base.exists() else qs.order_by('-published_at')
        elif section == 'short-fics':
            qs = qs.filter(target_word_count='50,000 – 80,000').order_by('-rank_score', '-total_views')
        else:
            qs = qs.order_by('-rank_score', '-total_views')

        total = qs.count()
        start = (page - 1) * self._PAGE_SIZE
        end   = start + self._PAGE_SIZE

        return Response({
            'tab':      tab,
            'section':  section,
            'page':     page,
            'has_next': end < total,
            'results':  StoryListSerializer(qs[start:end], many=True, context={'request': request}).data,
        })




# ── Author: my promotions ─────────────────────────────────────────────────────

_HIGHLIGHT_FLAGS = [
    # (flag field, expiry field, label shown to the author)
    ('is_featured',         'featured_expires_at',         'Featured'),
    ('is_editors_pick',     'editors_pick_expires_at',     "Editor's Pick"),
    ('is_world_famous',     'world_famous_expires_at',     'World Famous'),
    ('is_african_folktale', 'african_folktale_expires_at', 'African Folktale'),
    ('is_free_download',    'free_download_expires_at',    'Free Download'),
]


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def my_promotions(request):
    """GET /api/stories/my-promotions/

    Everything about how the author's books are being promoted in the app:
    SE promotion slots (live, scheduled, queued, ended) with dates and the
    book's views/unlocks during the promotion vs the same length of time
    before it, editorial highlights (Featured, Editor's Pick…) and promotion
    requests the author's editor has filed. Editor notes are not exposed."""
    from datetime import timedelta
    from django.db.models import Sum
    from django.utils import timezone
    from apps.editorial.models import StoryPromotion, SEPromotionRequest, TAB_CHOICES

    stories = list(Story.objects.filter(author=request.user))
    by_id   = {s.pk: s for s in stories}
    now     = timezone.now()
    today   = timezone.localdate()

    def story_info(s):
        return {
            'title': s.title, 'slug': s.slug,
            'cover_image': request.build_absolute_uri(s.cover_image.url) if s.cover_image else None,
            'has_banner': bool(s.banner_image),
        }

    def window_stats(story_id, start, end):
        if end < start:
            return {'views': 0, 'unlocks': 0}
        agg = StoryDailyStats.objects.filter(story_id=story_id, date__gte=start, date__lte=end) \
                                     .aggregate(v=Sum('views'), u=Sum('unlocks'))
        return {'views': agg['v'] or 0, 'unlocks': agg['u'] or 0}

    promos = []
    qs = (StoryPromotion.objects.filter(story_id__in=by_id)
          .select_related('se').order_by('-starts_at'))
    for p in qs:
        if p.status == StoryPromotion.STATUS_QUEUED:
            state = 'queued'
        elif p.status == StoryPromotion.STATUS_EXPIRED or p.expires_at <= now:
            state = 'ended'
        elif p.starts_at > now:
            state = 'scheduled'
        else:
            state = 'live'

        total_secs = max((p.expires_at - p.starts_at).total_seconds(), 1)
        elapsed    = min(max((now - p.starts_at).total_seconds(), 0), total_secs)
        start_d    = timezone.localtime(p.starts_at).date()
        end_d      = min(timezone.localtime(p.expires_at).date(), today)

        performance = None
        if state in ('live', 'ended'):
            span   = (end_d - start_d).days + 1
            during = window_stats(p.story_id, start_d, end_d)
            before = window_stats(p.story_id, start_d - timedelta(days=span), start_d - timedelta(days=1))
            change = (round((during['views'] - before['views']) * 100 / before['views'])
                      if before['views'] else None)
            performance = {'days_measured': span, 'during': during, 'before': before,
                           'views_change_pct': change}

        promos.append({
            'id':             p.pk,
            'story':          story_info(by_id[p.story_id]),
            'section':        p.get_category_display(),
            'state':          state,
            'starts_at':      p.starts_at.isoformat(),
            'expires_at':     p.expires_at.isoformat(),
            'duration_days':  max(round(total_secs / 86400), 1),
            'days_left':      max((p.expires_at - now).days, 0) if state in ('live', 'scheduled') else 0,
            'progress_pct':   round(elapsed * 100 / total_secs) if state != 'queued' else 0,
            'queue_position': p.queue_position if state == 'queued' else None,
            'promoted_by':    (p.se.get_full_name() or p.se.username) if p.se else 'HuxNovel editorial',
            'performance':    performance,
        })

    # The Promotion team's shelf placements
    try:
        from apps.promotion.models import Placement
        for pl in (Placement.objects.filter(story_id__in=by_id, cancelled=False)
                   .select_related('shelf').order_by('-starts_at')[:30]):
            st = pl.status(now)
            if st == 'paused':
                continue
            state = {'active': 'live', 'scheduled': 'scheduled'}.get(st, 'ended')
            end = pl.ends_at or (now + timedelta(days=3650))
            total_secs = max((end - pl.starts_at).total_seconds(), 1)
            elapsed = min(max((now - pl.starts_at).total_seconds(), 0), total_secs)
            performance = None
            if state in ('live', 'ended'):
                start_d = timezone.localtime(pl.starts_at).date()
                end_d = min(timezone.localtime(end).date(), today)
                span = (end_d - start_d).days + 1
                during = window_stats(pl.story_id, start_d, end_d)
                before = window_stats(pl.story_id, start_d - timedelta(days=span), start_d - timedelta(days=1))
                performance = {'days_measured': span, 'during': during, 'before': before,
                               'views_change_pct': (round((during['views'] - before['views']) * 100 / before['views'])
                                                    if before['views'] else None)}
            promos.append({
                'id': f'pl{pl.pk}', 'story': story_info(by_id[pl.story_id]), 'section': pl.shelf.name,
                'state': state, 'starts_at': pl.starts_at.isoformat(),
                'expires_at': pl.ends_at.isoformat() if pl.ends_at else None,
                'duration_days': max(round(total_secs / 86400), 1) if pl.ends_at else None,
                'days_left': max((end - now).days, 0) if state in ('live', 'scheduled') else 0,
                'progress_pct': round(elapsed * 100 / total_secs) if pl.ends_at else 0,
                'queue_position': None, 'promoted_by': 'HuxNovel Promotion team', 'performance': performance,
            })
    except Exception:
        pass

    highlights = []
    for s in stories:
        for flag, exp_field, label in _HIGHLIGHT_FLAGS:
            if getattr(s, flag, False):
                exp = getattr(s, exp_field, None)
                if exp and exp <= now:
                    continue
                highlights.append({'story': story_info(s), 'label': label,
                                   'expires_at': exp.isoformat() if exp else None})

    tab_labels = dict(TAB_CHOICES)
    requests_ = [{
        'story':      story_info(by_id[r.story_id]),
        'section':    f'{tab_labels.get(r.tab, r.tab)} · {r.section.replace("-", " ").title()}',
        'status':     r.status,
        'created_at': r.created_at.isoformat(),
        'reviewed_at': r.reviewed_at.isoformat() if r.reviewed_at else None,
    } for r in SEPromotionRequest.objects.filter(story_id__in=by_id).order_by('-created_at')[:20]]

    # Books put forward for promotion without a promotion banner: the
    # dashboard offers (optionally) to add one
    asked = (SEPromotionRequest.objects.filter(story_id__in=by_id, status__in=['pending', 'approved'])
             .order_by().values_list('story_id', flat=True).distinct())
    banner_asks = [story_info(by_id[i]) for i in asked if not by_id[i].banner_image]

    return Response({
        'summary': {
            'live':       sum(1 for p in promos if p['state'] == 'live'),
            'scheduled':  sum(1 for p in promos if p['state'] in ('scheduled', 'queued')),
            'ended':      sum(1 for p in promos if p['state'] == 'ended'),
            'highlights': len(highlights),
        },
        'promotions': promos,
        'highlights': highlights,
        'requests':   requests_,
        'banner_asks': banner_asks,
    })
