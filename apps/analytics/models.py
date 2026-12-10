from django.db import models
from django.conf import settings


class PageVisit(models.Model):
    DEVICE_MOBILE  = 'mobile'
    DEVICE_TABLET  = 'tablet'
    DEVICE_DESKTOP = 'desktop'
    DEVICE_BOT     = 'bot'
    DEVICE_CHOICES = [
        (DEVICE_MOBILE,  'Mobile'),
        (DEVICE_TABLET,  'Tablet'),
        (DEVICE_DESKTOP, 'Desktop'),
        (DEVICE_BOT,     'Bot'),
    ]

    ip_address  = models.GenericIPAddressField(null=True, blank=True)
    country     = models.CharField(max_length=100, blank=True, db_index=True)
    country_code= models.CharField(max_length=2,   blank=True)
    city        = models.CharField(max_length=100, blank=True)
    path        = models.CharField(max_length=500, db_index=True)
    referrer    = models.CharField(max_length=500, blank=True)
    device_type = models.CharField(max_length=10, choices=DEVICE_CHOICES, blank=True, db_index=True)
    browser     = models.CharField(max_length=80, blank=True)
    os          = models.CharField(max_length=80, blank=True)
    user        = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='page_visits',
    )
    created_at  = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'page_visits'
        ordering = ['-created_at']
        indexes  = [
            # a person's latest visits (master dashboard: last page, country…)
            models.Index(fields=['user', '-created_at'], name='page_visits_user_recent'),
            models.Index(fields=['created_at', 'country']),
            models.Index(fields=['created_at', 'device_type']),
        ]

    def __str__(self):
        return f'{self.ip_address} → {self.path} [{self.created_at:%Y-%m-%d}]'


class ScheduledJobRun(models.Model):
    """When each scheduled job last ran via /api/cron/run/ (the stand-in for
    celery beat when no worker is running)."""
    name          = models.CharField(max_length=60, unique=True)
    last_started  = models.DateTimeField(null=True, blank=True)
    last_finished = models.DateTimeField(null=True, blank=True)
    last_ok       = models.BooleanField(default=True)
    last_result   = models.TextField(blank=True)
    runs          = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'scheduled_job_runs'
        ordering = ['name']

    def __str__(self):
        return self.name


class InvestorUpdate(models.Model):
    """A milestone or note shown on the investor dashboard (written in admin)."""
    KINDS = [('milestone', 'Milestone'), ('release', 'Product release'), ('partnership', 'Partnership'),
             ('funding', 'Funding'), ('hire', 'Key hire'), ('note', "Founder's note")]
    date         = models.DateField()
    kind         = models.CharField(max_length=12, choices=KINDS, default='milestone')
    title        = models.CharField(max_length=200)
    body         = models.TextField(blank=True)
    is_published = models.BooleanField(default=True, help_text='Untick to hide it from investors.')
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'investor_updates'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.date} · {self.title}'


class MarketingSpend(models.Model):
    """Money spent on acquiring users, per month and channel (entered in admin).
    Used for CAC, LTV:CAC and payback on the investor dashboard."""
    CHANNELS = [('meta_ads', 'Meta ads (Facebook / Instagram)'), ('google_ads', 'Google ads'),
                ('tiktok_ads', 'TikTok ads'), ('influencers', 'Influencers'), ('app_store_ads', 'App store ads'),
                ('other', 'Other')]
    month      = models.DateField(help_text='Any day in the month; it is stored as the 1st.')
    channel    = models.CharField(max_length=20, choices=CHANNELS, default='meta_ads')
    amount_usd = models.DecimalField(max_digits=10, decimal_places=2)
    notes      = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = 'marketing_spend'
        ordering = ['-month', 'channel']
        verbose_name_plural = 'marketing spend'

    def save(self, *args, **kwargs):
        self.month = self.month.replace(day=1)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.month:%b %Y} · {self.get_channel_display()} · ${self.amount_usd}'


class CompanyExpense(models.Model):
    """Costs outside the app (entered in admin each month): editor/SE pay, staff,
    hosting… Taken off net revenue to get the profit investors share in."""
    CATEGORIES = [('editor_pay', 'Editor / SE pay'), ('staff', 'Staff & contractors'),
                  ('hosting', 'Hosting & services'), ('legal', 'Legal & accounting'),
                  ('office', 'Office & equipment'), ('other', 'Other')]
    month      = models.DateField(help_text='Any day in the month; it is stored as the 1st.')
    category   = models.CharField(max_length=20, choices=CATEGORIES, default='editor_pay')
    amount_usd = models.DecimalField(max_digits=12, decimal_places=2)
    notes      = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = 'company_expenses'
        ordering = ['-month', 'category']

    def save(self, *args, **kwargs):
        self.month = self.month.replace(day=1)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.month:%b %Y} · {self.get_category_display()} · ${self.amount_usd}'


class InvestorStake(models.Model):
    """An investor's share of the profit, set by an admin."""
    LOSS_NEGATIVE, LOSS_ZERO = 'negative', 'zero'
    LOSS_CHOICES = [(LOSS_NEGATIVE, 'Count losses (negative gain)'), (LOSS_ZERO, 'Loss months count as zero')]
    investor       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='stakes',
                                       limit_choices_to={'role': 'investor'})
    percentage     = models.DecimalField(max_digits=5, decimal_places=2, help_text='Share of monthly profit, e.g. 5.00')
    start_date     = models.DateField(help_text='Gains count from this month.')
    end_date       = models.DateField(null=True, blank=True, help_text='Last month that counts (blank = ongoing).')
    loss_handling  = models.CharField(max_length=10, choices=LOSS_CHOICES, default=LOSS_NEGATIVE)
    show_breakdown = models.BooleanField(default=True,
                                         help_text='Let the investor see how profit was reached (revenue, fees, costs).')
    notes          = models.CharField(max_length=200, blank=True)
    created_at     = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'investor_stakes'
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.investor} · {self.percentage}% from {self.start_date:%b %Y}'


class InvestorPayout(models.Model):
    """Money actually paid to an investor against their stake."""
    stake      = models.ForeignKey(InvestorStake, on_delete=models.CASCADE, related_name='payouts')
    date       = models.DateField()
    amount_usd = models.DecimalField(max_digits=12, decimal_places=2)
    reference  = models.CharField(max_length=120, blank=True, help_text='Bank / transfer reference.')
    notes      = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = 'investor_payouts'
        ordering = ['-date']

    def __str__(self):
        return f'{self.stake.investor} · ${self.amount_usd} on {self.date}'
