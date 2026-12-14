(() => {
  const body = document.body;
  const resumeId = Number(body.dataset.resumeId);
  const initialData = JSON.parse(body.dataset.initial || '{}');
  const initialOrder = JSON.parse(body.dataset.sectionOrder || '[]');
  const initialDesign = JSON.parse(body.dataset.design || '{}');
  const initialTemplateConfig = JSON.parse(body.dataset.templateConfig || '{}');

  const sections = {
    personal: {
      label: 'Personal Profile',
      description: 'Core contact information shown at the top of your resume.',
      fields: [
        ['name', 'Full name', 'text'],
        ['professional_headline', 'Professional headline', 'text'],
        ['email', 'Email', 'email'],
        ['phone', 'Phone', 'tel'],
        ['location', 'Location', 'text'],
        ['linkedin', 'LinkedIn URL', 'url'],
        ['github', 'GitHub URL', 'url'],
        ['website', 'Portfolio URL', 'url'],
      ],
    },
    summary: {
      label: 'Professional Summary',
      description: 'A concise overview based only on facts you have entered.',
      fields: [['summary', 'Summary', 'textarea']],
    },
    education: {
      label: 'Education',
      description: 'Add every relevant education entry.',
      fields: [
        ['institution_name', 'Institution', 'text'],
        ['degree', 'Degree', 'text'],
        ['department', 'Department', 'text'],
        ['semester', 'Semester', 'text'],
        ['start_year', 'Start year', 'number'],
        ['end_year', 'End year', 'number'],
        ['cgpa_or_percentage', 'CGPA / Percentage', 'text'],
        ['coursework', 'Relevant coursework', 'textarea'],
        ['academic_achievements', 'Academic achievements', 'textarea'],
      ],
    },
    skills: {
      label: 'Technical Skills',
      description: 'Keep skills specific and accurate.',
      fields: [
        ['skill_name', 'Skill', 'text'],
        ['skill_category', 'Category', 'text'],
        ['proficiency_level', 'Proficiency', 'text'],
      ],
    },
    projects: {
      label: 'Projects',
      description: 'Describe your contribution and measurable outcomes.',
      fields: [
        ['project_name', 'Project name', 'text'],
        ['role', 'Your role', 'text'],
        ['duration', 'Duration', 'text'],
        ['technologies', 'Technologies', 'text'],
        ['description', 'Description', 'textarea'],
        ['contributions', 'Contributions', 'textarea'],
        ['outcomes', 'Outcomes', 'textarea'],
        ['github_url', 'GitHub URL', 'url'],
        ['live_url', 'Live URL', 'url'],
      ],
    },
    experience: {
      label: 'Experience',
      description: 'Add internships, work, freelance, or entrepreneurial experience.',
      fields: [
        ['company_name', 'Organization', 'text'],
        ['job_title', 'Job title', 'text'],
        ['employment_type', 'Employment type', 'text'],
        ['start_date', 'Start date', 'date'],
        ['end_date', 'End date', 'date'],
        ['responsibilities', 'Responsibilities', 'textarea'],
        ['achievements', 'Achievements', 'textarea'],
        ['technologies', 'Technologies', 'text'],
      ],
    },
    certifications: {
      label: 'Certifications',
      description: 'Include credentials that are verifiable.',
      fields: [
        ['certification_name', 'Certification', 'text'],
        ['issuing_organization', 'Issuing organization', 'text'],
        ['issue_date', 'Issue date', 'date'],
        ['credential_id', 'Credential ID', 'text'],
        ['credential_url', 'Credential URL', 'url'],
      ],
    },
    achievements: {
      label: 'Achievements',
      description: 'Record recognized accomplishments without exaggeration.',
      fields: [
        ['achievement_title', 'Achievement', 'text'],
        ['category', 'Category', 'text'],
        ['date', 'Date', 'date'],
        ['organization', 'Organization', 'text'],
        ['description', 'Description', 'textarea'],
      ],
    },
  };

  const defaultOrder = Object.keys(sections);
  const state = {
    data: {
      personal: {},
      summary: '',
      education: [],
      skills: [],
      projects: [],
      experience: [],
      certifications: [],
      achievements: [],
      ...initialData,
    },
    order: Array.isArray(initialOrder) && initialOrder.length ? initialOrder : defaultOrder,
    design: {
      font: initialTemplateConfig.font || 'Inter',
      accent: initialTemplateConfig.accent || '#147d78',
      ...initialDesign,
    },
    templateLayout: body.dataset.template || 'ats-classic',
    resumeType: body.dataset.resumeType || 'student',
    targetRole: body.dataset.targetRole || '',
    activeSection: 'personal',
  };

  const editorContent = document.getElementById('editor-content');
  const sectionNav = document.getElementById('section-nav');
  const saveStatus = document.getElementById('save-status');
  const preview = document.getElementById('resume-preview');
  const addDialog = document.getElementById('add-section-dialog');
  let saveTimer;
  let zoom = 92;
  let generatedSuggestion = null;

  function makeElement(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function fieldInput(section, field, value, index) {
    const [key, label, type] = field;
    const wrapper = makeElement('div', `field${type === 'textarea' ? ' full' : ''}`);
    const labelElement = makeElement('label', '', label);
    let input;
    if (type === 'textarea') {
      input = document.createElement('textarea');
      input.rows = 3;
    } else {
      input = document.createElement('input');
      input.type = type;
    }
    input.value = value || '';
    input.dataset.section = section;
    input.dataset.key = key;
    if (index !== undefined) input.dataset.index = String(index);
    labelElement.append(input);
    wrapper.append(labelElement);
    return wrapper;
  }

  function renderNav() {
    sectionNav.replaceChildren();
    state.order.forEach((key) => {
      const button = makeElement('button', key === state.activeSection ? 'active' : '', sections[key]?.label || key);
      button.type = 'button';
      button.dataset.section = key;
      sectionNav.append(button);
    });
  }

  function renderEditor() {
    editorContent.replaceChildren();
    const key = state.activeSection;
    const config = sections[key];
    if (!config) return;

    const card = makeElement('section', 'editor-card');
    const header = makeElement('div', 'editor-card-header');
    const heading = makeElement('div');
    heading.append(makeElement('span', 'eyebrow', config.label));
    heading.append(makeElement('h2', '', config.label));
    heading.append(makeElement('p', '', config.description));
    header.append(heading);

    const moveControls = makeElement('div', 'entry-actions');
    const orderIndex = state.order.indexOf(key);
    if (orderIndex > 0) {
      const up = makeElement('button', 'text-button', 'Move up');
      up.type = 'button';
      up.dataset.action = 'move-up';
      moveControls.append(up);
    }
    if (orderIndex < state.order.length - 1) {
      const down = makeElement('button', 'text-button', 'Move down');
      down.type = 'button';
      down.dataset.action = 'move-down';
      moveControls.append(down);
    }
    if (key !== 'personal') {
      const remove = makeElement('button', 'text-button danger', 'Remove section');
      remove.type = 'button';
      remove.dataset.action = 'remove-section';
      moveControls.append(remove);
    }
    header.append(moveControls);
    card.append(header);

    if (key === 'personal') {
      const grid = makeElement('div', 'field-grid');
      config.fields.forEach((field) => grid.append(fieldInput(key, field, state.data.personal[field[0]])));
      card.append(grid);
    } else if (key === 'summary') {
      card.append(fieldInput(key, config.fields[0], state.data.summary));
    } else {
      const entries = state.data[key] || [];
      entries.forEach((entry, index) => {
        const entryCard = makeElement('div', 'entry-card');
        const grid = makeElement('div', 'field-grid');
        config.fields.forEach((field) => grid.append(fieldInput(key, field, entry[field[0]], index)));
        entryCard.append(grid);
        const actions = makeElement('div', 'entry-actions');
        const remove = makeElement('button', 'text-button danger', 'Remove entry');
        remove.type = 'button';
        remove.dataset.action = 'remove-entry';
        remove.dataset.index = String(index);
        actions.append(remove);
        entryCard.append(actions);
        card.append(entryCard);
      });
      const add = makeElement('button', 'add-entry', `+ Add ${config.label.replace(/s$/, '')}`);
      add.type = 'button';
      add.dataset.action = 'add-entry';
      card.append(add);
    }

    editorContent.append(card);
  }

  function text(value) {
    return value ? String(value) : '';
  }

  function appendPreviewSection(root, key, label, contentBuilder) {
    const section = makeElement('section', 'resume-section');
    section.dataset.section = key;
    section.append(makeElement('h2', '', label));
    contentBuilder(section);
    root.append(section);
  }

  function renderPreview() {
    preview.replaceChildren();
    preview.dataset.template = state.templateLayout;
    preview.style.fontFamily = `${state.design.font}, Arial, sans-serif`;
    preview.style.setProperty('--accent', state.design.accent);
    const data = state.data;
    const root = makeElement('div', 'resume-content');

    state.order.forEach((key) => {
      if (key === 'personal') {
        const personal = data.personal || {};
        const header = makeElement('header');
        header.dataset.section = 'personal';
        if (personal.profile_image) {
          const photo = document.createElement('img');
          photo.className = 'resume-profile-photo';
          photo.src = personal.profile_image;
          photo.alt = '';
          header.append(photo);
        }
        header.append(makeElement('h1', '', text(personal.name) || 'Your Name'));
        header.append(makeElement('p', 'resume-headline', text(personal.professional_headline) || 'Professional Profile'));
        const contact = makeElement('div', 'resume-contact');
        [
          personal.email,
          personal.phone,
          personal.location,
          personal.linkedin,
          personal.github,
          personal.website,
        ].filter(Boolean).forEach((item) => {
          const isUrl = /^https?:\/\//i.test(item);
          const node = isUrl ? document.createElement('a') : document.createElement('span');
          if (isUrl) node.href = item;
          node.textContent = item;
          contact.append(node);
        });
        header.append(contact);
        root.append(header);
      } else if (key === 'summary') {
        if (data.summary) {
          appendPreviewSection(root, 'summary', 'Professional Summary', (section) => {
            section.append(makeElement('p', 'resume-summary', data.summary));
          });
        }
      } else if (key === 'skills') {
        if (data.skills?.length) {
          appendPreviewSection(root, 'skills', sections.skills.label, (section) => {
            const list = makeElement('div', 'resume-skills');
            data.skills.forEach((item) => list.append(makeElement('span', '', item.skill_name)));
            section.append(list);
          });
        }
      } else {
        const entries = data[key] || [];
        if (!entries.length) return;
        appendPreviewSection(root, key, sections[key].label, (section) => {
          entries.forEach((item) => {
            const entry = makeElement('div', 'resume-item');
            const heading = makeElement('div', 'resume-item-heading');
            const title = key === 'education'
              ? item.institution_name
              : key === 'projects'
                ? item.project_name
                : key === 'experience'
                  ? item.job_title
                  : key === 'certifications'
                    ? item.certification_name
                    : item.achievement_title;
            const subtitle = key === 'education'
              ? item.degree
              : key === 'projects'
                ? item.role
                : key === 'experience'
                  ? item.company_name
                  : key === 'certifications'
                    ? item.issuing_organization
                    : item.organization;
            heading.append(makeElement('strong', '', text(title)));
            heading.append(makeElement('span', 'resume-item-meta', text(subtitle)));
            entry.append(heading);

            const meta = key === 'education'
              ? [item.start_year, item.end_year, item.cgpa_or_percentage].filter(Boolean).join(' · ')
              : key === 'projects'
                ? [item.duration, item.technologies].filter(Boolean).join(' · ')
                : key === 'experience'
                  ? [item.start_date, item.end_date, item.employment_type].filter(Boolean).join(' · ')
                  : key === 'certifications'
                    ? [item.issue_date, item.credential_id].filter(Boolean).join(' · ')
                    : [item.date, item.category].filter(Boolean).join(' · ');
            if (meta) entry.append(makeElement('p', 'resume-item-meta', meta));

            const details = key === 'education'
              ? [item.coursework, item.academic_achievements]
              : key === 'projects'
                ? [item.description, item.contributions, item.outcomes]
                : key === 'experience'
                  ? [item.responsibilities, item.achievements, item.technologies]
                  : key === 'certifications'
                    ? [item.credential_url]
                    : [item.description];
            details.filter(Boolean).forEach((detail) => entry.append(makeElement('p', '', detail)));
            section.append(entry);
          });
        });
      }
    });
    paginatePreview(root);
  }

  let currentPage = 1;
  let pageCount = 1;

  function paginatePreview(root) {
    preview.replaceChildren();
    const elements = [...root.children];
    const pageHeight = 1123;
    let page = makeElement('article', 'resume-page preview-page');
    page.dataset.template = state.templateLayout;
    page.style.fontFamily = `${state.design.font}, Arial, sans-serif`;
    page.style.setProperty('--accent', state.design.accent);
    preview.append(page);

    elements.forEach((element) => {
      page.append(element);
      if (page.scrollHeight > pageHeight && page.children.length > 1) {
        page.removeChild(element);
        page = makeElement('article', 'resume-page preview-page');
        page.dataset.template = state.templateLayout;
        page.style.fontFamily = `${state.design.font}, Arial, sans-serif`;
        page.style.setProperty('--accent', state.design.accent);
        page.append(element);
        preview.append(page);
      }
    });

    pageCount = preview.querySelectorAll('.resume-page').length;
    currentPage = Math.min(currentPage, pageCount);
    updatePageNavigation();
  }

  function updatePageNavigation() {
    document.getElementById('page-label').textContent = `A4 · Page ${currentPage} of ${pageCount}`;
    document.getElementById('page-prev').disabled = currentPage <= 1;
    document.getElementById('page-next').disabled = currentPage >= pageCount;
    const pages = [...preview.querySelectorAll('.resume-page')];
    pages.forEach((page, index) => page.hidden = index + 1 !== currentPage);
  }

  document.getElementById('page-prev').addEventListener('click', () => {
    currentPage = Math.max(1, currentPage - 1);
    updatePageNavigation();
  });
  document.getElementById('page-next').addEventListener('click', () => {
    currentPage = Math.min(pageCount, currentPage + 1);
    updatePageNavigation();
  });

  function queueSave() {
    saveStatus.textContent = 'Saving…';
    saveStatus.className = 'save-status saving';
    clearTimeout(saveTimer);
    saveTimer = setTimeout(saveResume, 650);
  }

  async function saveResume() {
    try {
      const response = await fetch(`/resumes/${resumeId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          data: state.data,
          section_order: state.order,
          design: state.design,
          resume_type: state.resumeType,
          target_role: state.targetRole,
        }),
      });
      if (!response.ok) {
        const payload = await response.json();
        throw new Error(payload.details?.join(' ') || payload.error || 'Autosave failed');
      }
      saveStatus.textContent = 'Saved';
      saveStatus.className = 'save-status';
    } catch (error) {
      saveStatus.textContent = error.message;
      saveStatus.className = 'save-status error';
    }
  }

  function updateFromInput(event) {
    const input = event.target;
    if (!input.dataset.section) return;
    const section = input.dataset.section;
    const key = input.dataset.key;
    if (section === 'personal') {
      state.data.personal[key] = input.value;
    } else if (section === 'summary') {
      state.data.summary = input.value;
    } else {
      const index = Number(input.dataset.index);
      state.data[section][index][key] = input.value;
    }
    renderPreview();
    queueSave();
  }

  function emptyEntry(section) {
    return Object.fromEntries(sections[section].fields.map(([key]) => [key, '']));
  }

  editorContent.addEventListener('input', updateFromInput);
  editorContent.addEventListener('change', updateFromInput);

  editorContent.addEventListener('click', (event) => {
    const button = event.target.closest('button[data-action]');
    if (!button) return;
    const action = button.dataset.action;
    const key = state.activeSection;
    const index = Number(button.dataset.index);

    if (action === 'add-entry') {
      state.data[key].push(emptyEntry(key));
      renderEditor();
      renderPreview();
      queueSave();
    } else if (action === 'remove-entry') {
      state.data[key].splice(index, 1);
      renderEditor();
      renderPreview();
      queueSave();
    } else if (action === 'remove-section') {
      state.order = state.order.filter((item) => item !== key);
      state.activeSection = state.order[0] || 'personal';
      renderNav();
      renderEditor();
      renderPreview();
      queueSave();
    } else if (action === 'move-up' || action === 'move-down') {
      const current = state.order.indexOf(key);
      const next = action === 'move-up' ? current - 1 : current + 1;
      [state.order[current], state.order[next]] = [state.order[next], state.order[current]];
      renderNav();
      renderEditor();
      renderPreview();
      queueSave();
    }
  });

  sectionNav.addEventListener('click', (event) => {
    const button = event.target.closest('button[data-section]');
    if (!button) return;
    state.activeSection = button.dataset.section;
    renderNav();
    renderEditor();
  });

  function renderAddOptions() {
    const options = document.getElementById('add-section-options');
    options.replaceChildren();
    Object.keys(sections).forEach((key) => {
      if (state.order.includes(key)) return;
      const button = makeElement('button', 'section-option');
      button.type = 'button';
      button.dataset.addSection = key;
      button.append(makeElement('span', '', sections[key].label));
      button.append(makeElement('span', '', '+'));
      options.append(button);
    });
  }

  document.getElementById('add-section-button').addEventListener('click', () => {
    renderAddOptions();
    addDialog.showModal();
  });

  document.getElementById('add-section-options').addEventListener('click', (event) => {
    const button = event.target.closest('button[data-add-section]');
    if (!button) return;
    const key = button.dataset.addSection;
    state.order.push(key);
    state.activeSection = key;
    addDialog.close();
    renderNav();
    renderEditor();
    renderPreview();
    queueSave();
  });

  document.getElementById('font-select').addEventListener('change', (event) => {
    state.design.font = event.target.value;
    renderPreview();
    queueSave();
  });

  document.getElementById('accent-input').addEventListener('input', (event) => {
    state.design.accent = event.target.value;
    renderPreview();
    queueSave();
  });

  document.getElementById('resume-type-select').addEventListener('change', (event) => {
    state.resumeType = event.target.value;
    queueSave();
  });

  document.getElementById('target-role-input').addEventListener('input', (event) => {
    state.targetRole = event.target.value;
    queueSave();
  });

  document.getElementById('template-select').addEventListener('change', async (event) => {
    const templateId = Number(event.target.value);
    if (!templateId) return;
    const option = event.target.options[event.target.selectedIndex];
    state.templateLayout = option.dataset.layout;
    state.design.accent = option.dataset.accent || state.design.accent;
    state.design.font = option.dataset.font || state.design.font;
    document.getElementById('accent-input').value = state.design.accent;
    document.getElementById('font-select').value = state.design.font;
    renderPreview();
    try {
      const response = await fetch(`/resumes/${resumeId}/template`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ template_id: templateId }),
      });
      if (!response.ok) throw new Error('Template could not be changed');
      saveStatus.textContent = 'Template updated';
      saveStatus.className = 'save-status';
      queueSave();
    } catch (error) {
      saveStatus.textContent = error.message;
      saveStatus.className = 'save-status error';
    }
  });

  function setZoom(nextZoom) {
    zoom = Math.max(55, Math.min(110, nextZoom));
    preview.style.transform = `scale(${zoom / 100})`;
    preview.style.marginBottom = `${(zoom - 100) * 2.97}mm`;
    document.getElementById('zoom-value').textContent = `${zoom}%`;
  }

  document.getElementById('zoom-in').addEventListener('click', () => setZoom(zoom + 8));
  document.getElementById('zoom-out').addEventListener('click', () => setZoom(zoom - 8));
  document.getElementById('preview-toggle').addEventListener('click', () => body.classList.toggle('preview-open'));

  const photoInput = document.getElementById('profile-photo-input');
  const photoPreview = document.getElementById('profile-photo-preview');
  const photoStatus = document.getElementById('profile-photo-status');
  document.getElementById('profile-photo-upload').addEventListener('click', async () => {
    if (!photoInput.files.length) {
      photoStatus.textContent = 'Choose a photo first.';
      return;
    }
    const formData = new FormData();
    formData.append('photo', photoInput.files[0]);
    photoStatus.textContent = 'Uploading…';
    try {
      const response = await fetch('/auth/profile/photo', { method: 'POST', body: formData });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || 'Upload failed');
      photoPreview.src = payload.profile_image;
      photoPreview.hidden = false;
      document.getElementById('profile-photo-remove').hidden = false;
      photoStatus.textContent = 'Photo updated.';
    } catch (error) {
      photoStatus.textContent = error.message;
    }
  });
  document.getElementById('profile-photo-remove').addEventListener('click', async () => {
    try {
      const response = await fetch('/auth/profile/photo', { method: 'DELETE' });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || 'Removal failed');
      photoPreview.hidden = true;
      photoPreview.removeAttribute('src');
      document.getElementById('profile-photo-remove').hidden = true;
      photoInput.value = '';
      photoStatus.textContent = 'Photo removed.';
    } catch (error) {
      photoStatus.textContent = error.message;
    }
  });

  const aiDialog = document.getElementById('ai-dialog');
  const aiTarget = document.getElementById('ai-target');
  const aiSuggestion = document.getElementById('ai-suggestion');
  const aiStatus = document.getElementById('ai-status');
  const aiApprove = document.getElementById('ai-approve');

  function renderAiTargets() {
    const options = [
      ['summary', 'summary', 'summary', 'Professional summary'],
      ['personal', 'professional_headline', 'personal', 'Professional headline'],
      ['projects', 'description', 'projects', 'Project description'],
      ['projects', 'contributions', 'projects', 'Project contributions'],
      ['projects', 'outcomes', 'projects', 'Project outcomes'],
      ['experience', 'responsibilities', 'experience', 'Responsibilities'],
      ['experience', 'achievements', 'experience', 'Experience achievements'],
      ['achievements', 'description', 'achievements', 'Achievement description'],
      ['education', 'coursework', 'education', 'Relevant coursework'],
    ];
    aiTarget.replaceChildren();
    options.forEach(([section, key, group, label]) => {
      const entries = state.data[group] || [];
      if (section === 'summary' || section === 'personal') {
        const option = document.createElement('option');
        option.value = JSON.stringify({ section, key, index: null });
        option.textContent = label;
        aiTarget.append(option);
        return;
      }
      entries.forEach((entry, index) => {
        const option = document.createElement('option');
        option.value = JSON.stringify({ section, key, index });
        option.textContent = `${label} · ${index + 1}`;
        aiTarget.append(option);
      });
    });
  }

  document.getElementById('ai-optimize-button').addEventListener('click', () => {
    renderAiTargets();
    aiSuggestion.value = '';
    aiStatus.textContent = '';
    aiApprove.disabled = true;
    generatedSuggestion = null;
    aiDialog.showModal();
  });

  document.getElementById('ai-generate').addEventListener('click', async () => {
    const target = JSON.parse(aiTarget.value || '{}');
    aiStatus.textContent = 'Generating a reviewable suggestion…';
    try {
      const response = await fetch('/chat/optimize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          resume_id: resumeId,
          task: document.getElementById('ai-task').value,
          section: target.section,
        }),
      });

      document.getElementById('ai-reject').addEventListener('click', () => {
        generatedSuggestion = null;
        aiSuggestion.value = '';
        aiStatus.textContent = 'Suggestion rejected. No changes were saved.';
        aiApprove.disabled = true;
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || 'Optimization failed');
      generatedSuggestion = payload.suggestion;
      aiSuggestion.value = payload.suggestion.suggestion;
      aiStatus.textContent = payload.suggestion.rationale || 'Review and edit before saving.';
      aiApprove.disabled = false;
    } catch (error) {
      aiStatus.textContent = error.message;
      aiApprove.disabled = true;
    }
  });

  aiApprove.addEventListener('click', async () => {
    if (!generatedSuggestion || !aiSuggestion.value.trim()) return;
    const target = JSON.parse(aiTarget.value || '{}');
    aiStatus.textContent = 'Saving approved changes…';
    try {
      const response = await fetch('/chat/approve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          resume_id: resumeId,
          approved: true,
          patches: [{
            section: target.section,
            key: target.key,
            index: target.index,
            value: aiSuggestion.value.trim(),
          }],
        }),
      });

      const exportDialog = document.getElementById('export-dialog');
      const exportStatus = document.getElementById('export-status');
      document.getElementById('export-button').addEventListener('click', () => {
        exportStatus.textContent = '';
        exportDialog.showModal();
      });
      document.getElementById('close-export').addEventListener('click', () => exportDialog.close());
      document.querySelectorAll('[data-export-format]').forEach((button) => {
        button.addEventListener('click', async () => {
          const format = button.dataset.exportFormat;
          exportStatus.textContent = `Generating ${format.toUpperCase()}…`;
          try {
            const response = await fetch(`/resumes/${resumeId}/export/${format}`, { method: 'POST' });
            const payload = await response.json();
            if (!response.ok) throw new Error(payload.error || 'Export failed');
            exportStatus.textContent = `${format.toUpperCase()} ready · version ${payload.version_number}`;
            window.location.href = payload.download_url;
          } catch (error) {
            exportStatus.textContent = error.message;
          }
        });

        const versionDialog = document.getElementById('version-dialog');
        const versionList = document.getElementById('version-list');
        async function loadVersions() {
          const response = await fetch(`/resumes/${resumeId}/versions`);
          const payload = await response.json();
          if (!response.ok) throw new Error(payload.error || 'Could not load versions');
          versionList.replaceChildren();
          if (!payload.versions.length) {
            versionList.textContent = 'No saved versions yet.';
            return;
          }
          payload.versions.forEach((version) => {
            const item = document.createElement('div');
            item.className = 'version-item';
            const detail = document.createElement('div');
            detail.append(Object.assign(document.createElement('strong'), { textContent: `Version ${version.version_number}` }));
            detail.append(Object.assign(document.createElement('span'), { textContent: new Date(version.created_at).toLocaleString() }));
            const restore = document.createElement('button');
            restore.className = 'button button-secondary';
            restore.type = 'button';
            restore.textContent = 'Restore';
            restore.addEventListener('click', async () => {
              if (!confirm(`Restore version ${version.version_number}? Current edits will remain in a new saved version only if you save them first.`)) return;
              const restoreResponse = await fetch(`/resumes/${resumeId}/versions/${version.version_number}/restore`, { method: 'POST' });
              const restorePayload = await restoreResponse.json();
              if (!restoreResponse.ok) {
                alert(restorePayload.error || 'Restore failed');
                return;
              }
              window.location.reload();
            });
            item.append(detail, restore);
            versionList.append(item);
          });
        }
        document.getElementById('save-version-button').addEventListener('click', async () => {
          await saveResume();
          const response = await fetch(`/resumes/${resumeId}/versions`, { method: 'POST' });
          const payload = await response.json();
          if (!response.ok) {
            alert(payload.error || 'Could not save version');
            return;
          }
          versionDialog.showModal();
          await loadVersions();
        });
        document.getElementById('close-version').addEventListener('click', () => versionDialog.close());
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.details?.join(' ') || payload.error || 'Save failed');
      const updated = payload.resume.content;
      state.data = updated;
      aiStatus.textContent = 'Approved changes saved.';
      aiApprove.disabled = true;
      renderEditor();
      renderPreview();
    } catch (error) {
      aiStatus.textContent = error.message;
    }
  });

  document.getElementById('font-select').value = state.design.font;
  document.getElementById('accent-input').value = state.design.accent;
  document.getElementById('resume-type-select').value = state.resumeType;
  document.getElementById('target-role-input').value = state.targetRole;
  renderNav();
  renderEditor();
  renderPreview();
  setZoom(zoom);
})();
