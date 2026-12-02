import re

from misc import KeyValue

# Tabs are tab stops every 2 columns, so a tab is one paragraph indent and two
# are a block indent.
TabWidth = 2


def clean(line):
  """A source line as the framer reads it: no trailing whitespace, no tabs."""
  return line.rstrip('\r\n\t ').expandtabs(TabWidth)


def frame(lines):
  """The frames these source lines make, in order."""
  framer, out = LineFramer(), []
  for line in lines:
    out.extend(framer.handle(clean(line)))
  out.extend(framer.finish())
  return out


class Frame:
  # The prefixes, if any, that this frame may begin with. These prefixes
  # are stripped from the frame.
  Prefixes = []

  # The number of empty lines that may be present in this frame before
  # the frame terminates
  MaxEmptyLines = 0

  WhitespaceCheck = re.compile(r"\s.*")

  def __init__(self, prefix=None):
    self.start = 1
    self.finished = False
    self.lines = []
    self.prefix = prefix
    self.plen = len(prefix) if prefix else 0
    self.empty_count = 0

  def add(self, line):
    self.empty_count = 0 if line else self.empty_count + 1
    if self.prefix:
      line = line.removeprefix(self.prefix)
    self.lines.append(line)

  def belongs(self, line):
    """ Test whether or not this line belongs to this frame """
    if self.finished:
      return False

    if line:
      # nonempty line
      if self.prefix is not None:
        return line.startswith(self.prefix)

    else:
      # empty line, must be under max empty lines
      if self.empty_count >= self.MaxEmptyLines:
        return False

    return True

  def finish(self):
    """ Signal that this frame is finished and return the frame to use
        (usally self) or None if it should be ignored (see EmptyFrame).
    """
    self.finished = True
    if self.empty_count > 0:
      # Strip trailing empty whitespace
      self.lines = self.lines[:-self.empty_count]

    return self

  def __repr__(self):
    return f"<{self.__class__.__name__} lines={len(self.lines)} prefix='{self.prefix}'>"

  def debug(self):
    ret = [self.__repr__()]
    ret.extend(f" |{l}" for l in self.lines)
    return '\n'.join(ret)

  def text(self):
    return '\n'.join(self.lines)


class EmptyFrame(Frame):
  """ A special kind of frame that consists only of empty lines """
  def __init__(self, start_count):
    super().__init__()
    self.empty_count = start_count

  def belongs(self, line):
    return not line

  def add(self, line):
    self.empty_count += 1

  def finish(self):
    """ This empty frame should be ignored unless it's more than one line """
    if self.empty_count > 1:
      self.lines = [''] * self.empty_count
      return self

  def __repr__(self):
    return f"<EmptyFrame lines={self.empty_count}>"


class InvalidFrame(Frame):
  """ An invalid frame will continue to accumulate until an empty line """
  pass


class MetadataFrame(Frame):
  """ A special frame containing metadata info for the article. This can
      only be the first frame at the top of the document and must follow
      the KeyValue format.

      TODO: Make this yaml
  """
  def belongs(self, line):
    return super().belongs(line) and KeyValue.KVRegex.match(line)


class CommentFrame(Frame):
  Prefixes = ['// ', '  // ']


class TitleFrame(Frame):
  Prefixes = ['']

  def belongs(self, line):
    return super().belongs(line) and not line[:1].isspace()


class ParagraphFrame(Frame):
  Prefixes = ['  ']

  def belongs(self, line):
    return super().belongs(line) and not line.startswith('  // ')


class BlockFrame(Frame):
  Prefixes = ['    ']
  MaxEmptyLines = 4
  # After a blank line, a directive line such as `quote:` starts a new block.
  DirectiveLine = re.compile(r"^ {4}\w+:( .*)?$")

  def belongs(self, line):
    if self.empty_count and self.DirectiveLine.match(line):
      return False
    return super().belongs(line)


class ListFrame(Frame):
  Prefixes = [' ' * 3, ' ' * 5, ' ' * 6]
  MaxEmptyLines = 1
  BlockLine = re.compile(r"^ {4}\S")

  def belongs(self, line):
    return super().belongs(line) and not self.BlockLine.match(line)


class PossibleFrame(Frame):
  """ A backtracking frame is used when there is more than one possibility for
      the current frame. Right now, it's just used for the first frame as
      either metadata, a title, or empty space.
  """
  def __init__(self, potentials):
    self.frames = potentials
    self.frames.append(InvalidFrame())

  def belongs(self, line):
    frames_belongs = [f for f in self.frames if f.belongs(line)]
    real_left = any(not isinstance(f, InvalidFrame) for f in self.frames)
    real_belongs = any(not isinstance(f, InvalidFrame) for f in frames_belongs)
    # Once a real candidate has been seen, the InvalidFrame fallback can't
    # keep this frame going on its own: the real candidate's frame has ended.
    if not frames_belongs or (real_left and not real_belongs):
      return False
    # Metadata ends at its first non key: value line; it doesn't become a title.
    if any(isinstance(f, MetadataFrame) and f.lines for f in self.frames) \
        and not any(isinstance(f, MetadataFrame) for f in frames_belongs):
      return False
    self.frames = frames_belongs
    return True

  def add(self, line):
    for frame in self.frames:
      frame.add(line)

  def finish(self):
    return self.frames[0]


class LineFramer:
  """ Takes text line by line and frames it. See frame(). """
  @staticmethod
  def prefix_map(frame_classes):
    """ Generate a list of prefix -> Frame class """
    ret = [(pfx, fc) for fc in frame_classes for pfx in fc.Prefixes]
    return sorted(ret, reverse=True, key=lambda x: len(x[0]))

  def __init__(self, frame_classes=None):
    # NB: The top of the article could be empty space, metadata, or a title frame
    #     So, we use the PossibleFrame to try them all and see which wins.
    fcs = frame_classes if frame_classes else Frame.__subclasses__()
    self.prefix_map = LineFramer.prefix_map(fcs)
    self.frame = PossibleFrame([EmptyFrame(0), MetadataFrame(), TitleFrame('')])
    self.empty_count = 0
    self.lineno = 0

  def handle(self, line):
    ret = None
    self.lineno += 1
    self.empty_count = self.empty_count + 1 if line else 0

    out = []
    if not self.frame.belongs(line):
      ret = self.frame.finish()
      out = [ret] if ret else []
      # A frame that allows blank lines (a block) drops its trailing ones, but
      # two or more of them are still a section break.
      if ret and not isinstance(ret, EmptyFrame) and ret.empty_count > 1:
        gap = EmptyFrame(ret.empty_count).finish()
        gap.start = self.lineno - ret.empty_count
        out.append(gap)
      self.frame = self._nextFrame(line)
      self.frame.start = self.lineno
      # A frame that allows one blank line (a list) ends on the second; the
      # blank line it kept still counts toward a section break.
      if isinstance(self.frame, EmptyFrame) and ret and not isinstance(ret, EmptyFrame) \
          and ret.empty_count == 1:
        self.frame.empty_count += 1
        self.frame.start -= 1

    self.frame.add(line)
    return out

  def finish(self):
    ret = self.frame.finish()
    return [ret] if ret else []

  def _nextFrame(self, line):
    r = self.__nextFrame(line)
    return r

  def __nextFrame(self, line):
    if not line:
      # Empty count has already been incremented for this line, which
      # will be sent to the frame right away, so subtract one
      return EmptyFrame(self.empty_count)

    for pfx, frame_class in self.prefix_map:
      # The empty prefix (titles) matches anything; it only takes unindented lines.
      if line.startswith(pfx) and (pfx or not line[:1].isspace()):
        return frame_class(prefix=pfx)

    return InvalidFrame()
