from django.contrib import admin
from .models import (CompanyExpense, InvestorPayout, InvestorStake, InvestorUpdate, MarketingSpend, PageVisit,
                     ScheduledJobRun)


@admin.register(PageVisit)
class PageVisitAdmin(admin.ModelAdmin):
    list_display  = ('created_at', 'path', 'country', 'city', 'device_type', 'browser', 'ip_address', 'user')
    list_filter   = ('device_type', 'country', 'browser')
    search_fields = ('ip_address', 'path', 'country', 'city', 'referrer')
    readonly_fields = ('created_at',)
    date_hierarchy  = 'created_at'


@admin.register(ScheduledJobRun)
class ScheduledJobRunAdmin(admin.ModelAdmin):
    """When each scheduled job last ran (via /api/cron/run/)."""
    list_display    = ('name', 'last_started', 'last_finished', 'last_ok', 'runs', 'last_result')
    readonly_fields = list_display


@admin.register(InvestorUpdate)
class InvestorUpdateAdmin(admin.ModelAdmin):
    """Milestones and notes on the investor dashboard (/investor/)."""
    list_display = ('date', 'kind', 'title', 'is_published')
    list_filter = ('kind', 'is_published')
    search_fields = ('title', 'body')


@admin.register(MarketingSpend)
class MarketingSpendAdmin(admin.ModelAdmin):
    """Acquisition spend per month and channel — drives CAC on the investor dashboard."""
    list_display = ('month', 'channel', 'amount_usd', 'notes')
    list_filter = ('channel',)
    date_hierarchy = 'month'


@admin.register(CompanyExpense)
class CompanyExpenseAdmin(admin.ModelAdmin):
    """Monthly costs (editor pay, staff, hosting…) — taken off profit for investor returns."""
    list_display = ('month', 'category', 'amount_usd', 'notes')
    list_filter = ('category',)
    date_hierarchy = 'month'


class InvestorPayoutInline(admin.TabularInline):
    model = InvestorPayout
    extra = 0


@admin.register(InvestorStake)
class InvestorStakeAdmin(admin.ModelAdmin):
    """Each investor's share of profit and how their returns are shown."""
    list_display = ('investor', 'percentage', 'start_date', 'end_date', 'loss_handling', 'show_breakdown')
    list_filter = ('loss_handling', 'show_breakdown')
    inlines = [InvestorPayoutInline]
