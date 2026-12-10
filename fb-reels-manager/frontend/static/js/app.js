document.addEventListener('alpine:init', () => {
    Alpine.data('app', () => ({
        activeTab: 'dashboard',
        darkMode: localStorage.getItem('darkMode') === 'true',
        stats: { total_pages: 0, total_reels: 0, downloaded_reels: 0, storage_mb: 0 },
        pages: [],
        reels: [],
        newPageUrl: '',
        searchQuery: '',
        selectedPageFilter: '',
        downloadedOnly: false,
        loading: false,
        toastMessage: '',
        toastType: 'success',
        
        // Video Modal
        modalOpen: false,
        activeReel: null,
        theaterMode: false,

        init() {
            this.fetchStats();
            this.fetchPages();
            this.fetchReels();
            
            // Watchers
            this.$watch('darkMode', val => {
                localStorage.setItem('darkMode', val);
            });
        },

        showToast(message, type = 'success') {
            this.toastMessage = message;
            this.toastType = type;
            setTimeout(() => {
                this.toastMessage = '';
            }, 3500);
        },

        async fetchStats() {
            try {
                const res = await fetch('/api/stats');
                this.stats = await res.json();
            } catch (e) {
                console.error(e);
            }
        },

        async fetchPages() {
            try {
                const res = await fetch('/api/pages');
                this.pages = await res.json();
            } catch (e) {
                console.error(e);
            }
        },

        async fetchReels() {
            try {
                let url = `/api/reels?limit=100`;
                if (this.selectedPageFilter) url += `&page_id=${this.selectedPageFilter}`;
                if (this.searchQuery) url += `&search=${encodeURIComponent(this.searchQuery)}`;
                if (this.downloadedOnly) url += `&downloaded_only=true`;

                const res = await fetch(url);
                this.reels = await res.json();
            } catch (e) {
                console.error(e);
            }
        },

        async addPage() {
            if (!this.newPageUrl) return;
            this.loading = true;
            try {
                const res = await fetch('/api/pages', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ url: this.newPageUrl })
                });
                if (!res.ok) {
                    const err = await res.json();
                    throw new Error(err.detail || 'Failed to add page');
                }
                this.newPageUrl = '';
                this.showToast('Page added and reels synced successfully!');
                this.fetchPages();
                this.fetchReels();
                this.fetchStats();
            } catch (e) {
                this.showToast(e.message, 'error');
            } finally {
                this.loading = false;
            }
        },

        async deletePage(id) {
            if (!confirm('Are you sure you want to delete this page and all its reels?')) return;
            try {
                await fetch(`/api/pages/${id}`, { method: 'DELETE' });
                this.showToast('Page deleted successfully.');
                this.fetchPages();
                this.fetchReels();
                this.fetchStats();
            } catch (e) {
                this.showToast('Failed to delete page', 'error');
            }
        },

        async syncReels(pageId = null) {
            this.loading = true;
            try {
                await fetch('/api/reels/sync', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ page_id: pageId })
                });
                this.showToast('Sync initiated in background...');
                setTimeout(() => {
                    this.fetchReels();
                    this.fetchStats();
                }, 3000);
            } catch (e) {
                this.showToast('Sync failed', 'error');
            } finally {
                this.loading = false;
            }
        },

        async downloadReel(reelId) {
            try {
                await fetch('/api/reels/download', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ reel_id: reelId })
                });
                this.showToast('Download started in background...');
                setTimeout(() => {
                    this.fetchReels();
                    this.fetchStats();
                }, 4000);
            } catch (e) {
                this.showToast('Download failed', 'error');
            }
        },

        openPlayer(reel) {
            this.activeReel = reel;
            this.modalOpen = true;
        },

        closePlayer() {
            this.modalOpen = false;
            this.activeReel = null;
        }
    }));
});
