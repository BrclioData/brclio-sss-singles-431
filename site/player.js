'use strict';

const element = id => document.getElementById(id);
const dialog = element('player');
const pageSize = 30;
let catalog = [];
let page = 0;
let activeSong;
let activeKind;
let media;
let feedUrl;
let feedBase;

function node(tag, text, className) {
  const item = document.createElement(tag);
  if (text) item.textContent = text;
  if (className) item.className = className;
  return item;
}

function releaseMedia() {
  if (!media) return;
  const previous = media;
  media = null;
  previous.pause();
  previous.removeAttribute('src');
  previous.load();
  previous.remove();
}

function mediaUrl(file) {
  const published = new URL(file.playback_url || file.path, feedUrl);
  const canonicalOrigin = feedBase ? new URL(feedBase, feedUrl).origin : published.origin;
  if (file.path && canonicalOrigin !== feedUrl.origin) {
    return new URL(file.path, feedUrl).href;
  }
  return published.href;
}

function selectSong(song, kind, autoplay) {
  releaseMedia();
  activeSong = song;
  activeKind = kind;
  const current = document.createElement(kind);
  media = current;
  current.controls = true;
  current.preload = 'metadata';
  current.playsInline = true;
  current.src = mediaUrl(song[kind]);
  element('screen').replaceChildren(current);
  element('player-title').textContent = song.title;
  const kindLabel = kind === 'audio' ? '音频' : '视频';
  element('player-kind').textContent = '原' + kindLabel;
  element('switch-kind').textContent = kind === 'audio' ? '切换到视频' : '切换到音频';
  element('open-file').href = current.src;
  element('open-file').textContent = '打开' + kindLabel + '原件';
  element('file-label').textContent = kindLabel + '直链';
  element('file-url').value = current.src;
  element('copy-status').textContent = '';
  element('player-status').textContent = '';
  current.addEventListener('error', () => {
    if (media === current) element('player-status').textContent = '浏览器未能播放该文件。请尝试打开原件。';
  });
  const url = new URL(location.href);
  url.searchParams.set('song', song.work_id);
  url.searchParams.set('play', kind);
  history.replaceState(null, '', url);
  if (!dialog.open) {
    dialog.showModal();
    element('player-title').focus();
  }
  if (autoplay) current.play().catch(() => {
    if (current === media && !current.error) element('player-status').textContent = '点播放按钮开始播放。';
  });
}

function playButton(song, kind, label) {
  const button = node('button', label);
  button.type = 'button';
  button.setAttribute('aria-label', label + ' · ' + song.title);
  button.addEventListener('click', () => selectSong(song, kind, true));
  return button;
}

function render(reset) {
  if (reset) page = 0;
  const query = element('search').value.trim().toLowerCase();
  const category = element('category').value;
  const songs = catalog.filter(song => (!category || song.category === category)
    && (song.title + ' ' + song.work_id).toLowerCase().includes(query));
  const pages = Math.ceil(songs.length / pageSize);
  element('count').textContent = songs.length ? '找到 ' + songs.length + ' 首' : '没有找到匹配的曲目。';
  const rows = document.createDocumentFragment();
  for (const song of songs.slice(page * pageSize, (page + 1) * pageSize)) {
    const item = node('li');
    const info = node('div');
    info.append(node('div', song.title, 'song-title'), node('div', song.category, 'song-meta'));
    const controls = node('div', null, 'controls');
    controls.append(playButton(song, 'audio', '听音频'), playButton(song, 'video', '看视频'));
    item.append(info, controls);
    rows.append(item);
  }
  element('songs').replaceChildren(rows);
  element('pagination').hidden = pages <= 1;
  element('page').textContent = '第 ' + (page + 1) + ' 页 / 共 ' + pages + ' 页';
  element('prev').disabled = page === 0;
  element('next').disabled = page + 1 >= pages;
}

function movePage(step) {
  page += step;
  render(false);
  element('count').scrollIntoView({block: 'start'});
  element('songs').querySelector('button')?.focus({preventScroll: true});
}

element('search').addEventListener('input', () => render(true));
element('category').addEventListener('change', () => render(true));
element('next').addEventListener('click', () => movePage(1));
element('prev').addEventListener('click', () => movePage(-1));
element('switch-kind').addEventListener('click', () => {
  selectSong(activeSong, activeKind === 'audio' ? 'video' : 'audio', true);
});
element('close').addEventListener('click', () => dialog.close());
element('copy-file').addEventListener('click', async () => {
  const address = element('file-url');
  const link = address.value;
  try {
    await navigator.clipboard.writeText(link);
    if (address.value === link) element('copy-status').textContent = '已复制链接。';
  } catch {
    if (address.value !== link) return;
    address.focus();
    address.select();
    element('copy-status').textContent = '已选中链接，可以手动复制。';
  }
});
dialog.addEventListener('close', () => {
  releaseMedia();
  const url = new URL(location.href);
  url.searchParams.delete('song');
  url.searchParams.delete('play');
  history.replaceState(null, '', url);
});

async function loadCatalog() {
  const response = await fetch('./tracks.json');
  if (!response.ok) throw Error(String(response.status));
  const feed = await response.json();
  feedUrl = new URL(response.url);
  feedBase = feed.base_url;
  catalog = feed.works;
  element('inventory').textContent = catalog.length + ' 首单曲 · 原音频和带声原视频 · 不含合集';
  for (const category of new Set(catalog.map(song => song.category).filter(Boolean))) {
    element('category').add(new Option(category, category));
  }
  render(true);
  const params = new URLSearchParams(location.search);
  const linked = catalog.find(song => song.work_id === params.get('song'));
  if (linked) selectSong(linked, params.get('play') === 'video' ? 'video' : 'audio', false);
}

loadCatalog().catch(() => {
  element('inventory').textContent = '未能读取曲目。请检查服务是否提供 tracks.json，然后刷新。';
});
